#!/usr/bin/env python3
"""Build game_jsons/lunch_thief.json — Lunch Thief (Cheese Thief retheme).

Skeleton: the wave-3 Water Fight build (hidden Ludio roles, private per-player
notifications from precomputed spaIndex-aligned lists in smart-parallel blocks,
a free-talk conversation group, one simultaneous target vote, scripted
resolution) — no card widget, so the game runs on the plain `dist` bundle.

The night (Ankit's 2026-10-11 rework of the Cheese Thief rules, to cut the luck):
- Everyone ROLLS an hour 1-6 a.m. (no choosing: picking hours invited table-talk metagame). The roll is
  a dice sound + a tumbling die on every camera at once. The die never lands - cameras are public - and
  each player's hour arrives in a private notification.
- One Colleague is secretly the SNACKER (every player count). Whenever the Snacker wakes they take
  something from the fridge, and everyone awake with them is told "<name> took something".
- The night is called hour by hour. Everyone awake at the same hour shares a private breakout room
  (createConversationGroup) and is told who is there and whether the sandwich is still in the fridge.
- At their hour the Thief chooses: take the sandwich now, or back off and wake again at a random LATER
  hour (not at 6 a.m., the last hour: then they must take it). A take is announced in exactly the
  Snacker's words, so a witness never knows for sure which taker was the thief.
- Every occupied hour runs the same fixed timeline (arrive, a choice window, the result) whether or not
  anyone acts - otherwise the length of an hour would tell the room the thief was among them.
- A colleague awake alone may peek at one other player's rolled hour (5+ players, as before).
After 6 a.m. the Thief recruits Accomplices per the rulebook's follower rules: 4 players none; 5 players
5 or more players any one player of the thief's choosing (at 7 the
accomplice is not told who the Thief is). Day: 3 minutes of talk, one simultaneous vote; the most-voted
player(s) are searched (only with 2+ votes), and the reveal draws the vote arrows one voter at a time. Thief searched ->
Colleagues +2; else Thief +3, Accomplices +2.

Standard kit: tutorial createMixVote in the validator-approved hoisted form,
the Emeralds play-again host vote + postGame winner, spectator transitions per
BUILD_BRIEF.md. All player-facing copy lives in gameInitOptions.strings.Default.

  python3 scripts/lunch_thief/gen_lunch_thief.py
  python3 documentation/validate_game_json.py game_jsons/lunch_thief.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "lunch_thief_images.json")))
OUT = os.path.join(REPO, "game_jsons", "lunch_thief.json")

HOURS = [1, 2, 3, 4, 5, 6]
ROLL_CARD_SECONDS = 12    # your role + your rolled hour (secret info)
ARRIVE_SECONDS = 4        # each occupied hour: who is here, is the sandwich still there
WINDOW_SECONDS = 15       # each hour's window: trivia for all + the thief's / peeker's choice, side by side
NO_TRIVIA_WINDOW_SECONDS = 8   # without trivia the window is just the one-click choice (Ankit 2026-10-26)
TRIVIA_ANSWER_SECONDS = 4 # the hour's right answer, shown to everyone
RESULT_SECONDS = 5       # the kitchen result for whoever is awake
TRIVIA_ROUNDS = 15        # questions fetched once per game: 6 a round, then they come round again
TRIVIA_QS = {"qnt": 6 * TRIVIA_ROUNDS, "minDifficulty": 1, "maxDifficulty": 2}   # Team Trivia's bank
ARROW_SECONDS = 1         # each voter's arrow at the reveal (whole seconds only)
DAY_RESULT_SECONDS = 2    # the day vote's result stays up this long
DICE_DELAY = 2            # the 1.15 s dice sound, then a beat
RECRUIT_SECONDS = 12
TALK_SECONDS = 180          # players asked for longer to talk (2026-10-19)
DAY_VOTE_SECONDS = 30
MIN_SEARCH_VOTES = 2        # the most-voted player is searched only with at least this many votes

# Accomplices recruited after 6 a.m., by player count: at most ONE (Ankit 2026-10-11 - the Snacker's
# false positives and the thief's back-off already tilt things the thief's way).
# 5+ players: the thief's free choice of any one player. 2-3 and 9-12
# are fallbacks for a roster that shrinks/grows outside 4-8 mid-game.
RECRUIT_TABLE = {2: 0, 3: 0, 4: 0, 5: 1, 6: 1, 7: 1, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1}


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


def lt(a, b):
    return S("lessThan", a, b)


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


def player_at(index_param):
    return sel_at(C("list", "players"), index_param)


def minus(list1_param, list2_param):
    return S("listsSubtract", list1_param, list2_param)


def has(list_param, element_param):
    return S("contains", list_param, element_param)


def is_empty(list_var):
    return eq(X("arg1", length(C("list", list_var))), P("arg2", 0))


def not_empty(list_var):
    return gt(X("arg1", length(C("list", list_var))), P("arg2", 0))


def connected_duration(player_var, seconds):
    """Timed single-actor action: full duration if the actor is connected, else 1 s."""
    return ifelse(X("condition", has(X("list", S("allConnectedUsers")), C("element", player_var))),
                  P("thenValue", seconds), P("elseValue", 1))


def hour_label(h):
    return f"hourLabels.{h - 1}"


def label_of(hour_var):
    """'4 a.m.' for a cached hour number."""
    return sel_at(C("list", "hourLabels"), X("index", S("dec", C("arg", hour_var))))


# ── strings ─────────────────────────────────────────────────────────────────
LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
NEXT = "https://res.cloudinary.com/liars-club/image/upload/icons/next-svgrepo-com.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


ROLE_IDS = ["colleague", "snacker", "thief", "accomplice", "raider"]
ROLE_NAMES = {"colleague": "Colleague", "snacker": "Snacker", "thief": "Lunch Thief", "accomplice": "Accomplice",
              "raider": "Fridge Raider"}
ROLE_IMGS = {r: r for r in ROLE_IDS}   # image aliases == role ids
HOUR_LABELS = [f"{h} a.m." for h in HOURS]
CLOCK_IMGS = [f"clock_{h}" for h in HOURS]
TAKE, WAIT = "Take it now", "Come back later"

STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "sleepImg": "sleeping",
    "fullImg": "fridge_full",
    "emptyImg": "fridge_empty",
    "sandwichImg": "sandwich",
    "grabImg": "grab",
    "theftImg": "theft",
    "knowItAllImg": "knowitall",
    "getawayImg": "getaway",
    "clockImgs": CLOCK_IMGS,
    "roleImgs": ROLE_IMGS,
    "nobodyWord": "nobody",
    "welcomeHeader": "Welcome to Lunch Thief!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    "tut1Header": "How to play: Lunch Thief",
    "tut1Text": "A sandwich is about to vanish from the office fridge. Every round one of you is secretly the <b>Lunch Thief</b>; everyone else is a <b>Colleague</b>, and one colleague is secretly the <b>Snacker</b>. Colleagues win by catching the thief in the morning vote. The thief wins by talking their way out - and by recruiting <b>Accomplices</b> along the way.",
    "tut2Header": "Roll for your hour",
    "tut2Text": "Everyone rolls a die: that is the hour, <b>1 to 6 a.m.</b>, your alarm goes off and you visit the kitchen. Only you learn your number. The night is then called hour by hour, and everyone awake at the same hour <b>meets in a private room</b>: you see who else is there, and whether the sandwich is still in the fridge. Every hour, awake or asleep, everyone also answers a <b>trivia question</b> - so nobody can tell who is up. In the morning the <b>office know-it-alls</b> (most right) get +1 point.",
    "tut2TextNoTrivia": "Everyone rolls a die: that is the hour, <b>1 to 6 a.m.</b>, your alarm goes off and you visit the kitchen. Only you learn your number. The night is then called hour by hour, and everyone awake at the same hour <b>meets in a private room</b>: you see who else is there, and whether the sandwich is still in the fridge. Every hour lasts the same time, awake or asleep, so nobody can tell who is up.",
    # the host's version choice at the start: with or without the night-shift trivia (Ankit 2026-10-19)
    "gameModeTitle": "Game Mode",
    "gameModeQuestion": "Which version do you want to play? Without trivia, the night is just the kitchen - no questions and no know-it-all point.",
    "gameModeTargets": ["With trivia", "No trivia"],
    "gameModeOptions": {"With trivia": opt(LIKE, "green"), "No trivia": opt(NEXT, "gold")},
    "tut3Header": "The thief and the Snacker",
    "tut3Text": "When the thief wakes, they can <b>take the sandwich</b> - or <b>back off</b> and wake again at a random later hour (not at 6 a.m.: then they must take it). The <b>Snacker</b> is a colleague who grabs a snack every time they wake. Anyone in the room sees <b>who took something</b> - they show up as a <b>Fridge Raider</b> on your screen - but not what, so you never know for sure whether it was the thief or the Snacker. Alone in the kitchen (5 or more players)? You may <b>peek at one player's roll</b>.",
    "tut4Header": "Accomplices",
    "tut4Text": "After 6 a.m. the thief recruits. <b>4 players:</b> no accomplice. <b>5 or more players:</b> the thief picks any one player - their free choice, witness or not. The accomplice switches sides and wins with the thief, and the two of you see each other's role.",
    "tut5Header": "Morning meeting",
    "tut5Text": "Three minutes of talk: everyone says when they were in the kitchen and what they saw. <b>Lying is allowed</b> and nobody can prove anything. When half of you click VOTE NOW, the vote begins: everyone points at one player, and the most-voted player is searched (a tie: everyone tied is searched) - but only with <b>at least 2 votes</b>. Otherwise nobody is searched and the thief walks.",
    "tut6Header": "Scoring",
    "tut6Text": "Thief searched: every <b>Colleague +2</b> (accomplices get nothing). Thief walks: <b>Thief +3</b>, each <b>Accomplice +2</b>. Roles are re-dealt every round; after every round the host decides whether to keep going. Highest total wins.",
    "clipTitle": "Lunch Thief",
    "thiefCardHeader": "You are the Lunch Thief",
    "thiefCardText": "When your alarm goes off, take the sandwich - or back off and try again at a random later hour. Anyone in the kitchen with you sees you take <i>something</i>.",
    "snackerCardHeader": "You are the Snacker",
    "snackerCardText": "You are a Colleague with a habit: every time you wake you <b>grab a snack</b>, and anyone in the kitchen sees you take something. That makes you look like the thief - and gives the thief cover.",
    "colleagueCardHeader": "You are a Colleague",
    "colleagueCardText": "Someone in this office is about to steal a sandwich. Remember who you see in the kitchen, and catch the thief in the morning vote.",
    "rollCardFmt": "($1)<br/><br/>You rolled a <b>($2)</b>: your alarm goes off at <b>($3)</b>. It stays on your camera all night - only you can see it.",
    "lightsOutHeader": "Lights out",
    "lightsOutText": "Everyone falls asleep at their desk. When your alarm goes off you wake up in the kitchen with whoever else rolled your hour.",
    "hourLabels": HOUR_LABELS,
    "nightIndicator": "🌙",
    "nightHeaderFmt": "The office kitchen, ($1)",
    "arrivalFmt": "It's ($1). ($2)<br/>($3)",
    "companyFmt": "In the kitchen right now: <b>($1)</b>.",
    "aloneLine": "You are alone in the kitchen.",
    "fullLine": "The sandwich is <b>still in the fridge</b>.",
    "goneLine": "The sandwich is <b>already GONE</b>.",
    "choiceTitle": "The sandwich is right there...",
    "choiceFmt": "It's ($1). Take the sandwich now, or back off and wake again at a random later hour?",
    "choiceTargets": [TAKE, WAIT],
    "choiceOptions": {TAKE: opt(LIKE, "green"), WAIT: opt(NEXT, "gold")},
    "youTookLine": "You take the sandwich. ",
    "youWaitFmt": "You back off. Your alarm is reset for <b>($1)</b>. ",
    "alarmScoreFmt": "⏰ ($1) a.m.",
    "youSnackLine": "You grab a yogurt. ",
    "sawTakeFmt": "<b>($1)</b> took something from the fridge.",
    "nobodyTookLine": "Nobody else touches the fridge.",
    "peekTitle": "Nobody else is here...",
    "peekQuestion": "You are alone in the kitchen. Peek at one player's alarm clock to learn the hour they rolled - or don't.",
    "peekLineFmt": "<br/>You peeked: <b>($1)</b> rolled <b>($2)</b>.",
    # every player's trivia question, every hour (Team Trivia's bank, getTriviaQuestions)
    "triviaTitle": "Night-shift trivia",
    "triviaAnswerFmt": "The answer: <b>($1)</b>",
    # the end-of-round summary: one line per hour, then who was who
    "nobodyAwake": "nobody awake",
    "hourLineFmt": "<b>($1)</b> ($2)($3)($4)($5)",
    "logTookFmt": " - <b>($1) took the sandwich</b>",
    "logWaitFmt": " - ($1) backed off till ($2)",
    "logSnackFmt": " - ($1) grabbed a snack",
    "logPeekFmt": " - ($1) peeked at ($2)'s roll",
    "summaryCaughtHeader": "Caught red-handed!",
    "summaryEscapedHeader": "The thief walks!",
    "summaryFmt": "($1)<br/><br/>Thief <b>($2)</b> · Snacker <b>($3)</b> · Accomplices <b>($4)</b><br/>Searched <b>($5)</b>",
    "knowItAllHeader": "The office know-it-alls",
    "knowItAllFmt": "<b>($1)</b> got the most trivia right last night (($2) of 6) and get <b>+1 point</b>. Insufferable.",
    "recruitTitle": "Recruit an accomplice",
    "recruitQuestion": "Pick a player to cut in on the sandwich. They switch sides and win with you.",
    "afterHeader": "After hours",
    "thiefAfterFmt": "Your accomplices: <b>($1)</b>. They win with you - keep each other out of the frame.",
    "accKnowFmt": "<b>($1)</b> cut you in on the sandwich. You are now an <b>Accomplice</b>: you win if ($1) is NOT the one searched in the morning - even if you are.($2)",
    "partnerFmt": "<br/>Your fellow accomplice: <b>($1)</b>.",
    "readyHeader": "Are you ready to move on?",
    "readyText": "Once enough people have clicked Ready, the game will proceed!",
    "morningHeader": "9 a.m. - the sandwich is gone!",
    "morningText": "Someone took it. You have three minutes to work out who: say when you were in the kitchen and who you saw take something. Lying is allowed.",
    "talkTitle": "Morning meeting - 3 minutes",
    "talkQuestion": "Who took the sandwich? Talk it out on voice. When half of you click VOTE NOW, the vote starts.",
    "voteNowTargets": ["VOTE NOW"],
    "voteNowOptions": {"VOTE NOW": opt(NEXT, "green")},
    "talkIndicator": "🥪",
    "dayTitle": "Who is the Lunch Thief?",
    "dayQuestion": "Point at the thief. The most-voted player gets searched - if there is a tie, everyone tied is searched. It takes at least 2 votes to search anyone.",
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
    words = {4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}
    return {w: {"qnt": n, "presets": [{"thief": 1}, {"snacker": 1}, {"colleague": n - 2}]}
            for n, w in words.items()}


def role(rid, team, description, prefix, default=False, required=False):
    return {
        "roleInfo": {"id": rid, "name": ROLE_NAMES[rid], "description": description,
                     "avatar": IMG[rid], "team": team, "prefix": prefix},
        "isDefaultRole": default,
        "isRequired": required,
    }


game_init = {
    "allowRecorder": True,
    "roleConfirmation": False,
    "useDefaultRoles": True,
    "allowPlayerBecomeSpectator": True,
    "allowSpectatorBecomePlayer": True,
    "minPlayers": 4,
    "maxPlayers": 8,
    "preferredPlayersQnt": [5, 6, 7, 8],
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "timePerRound": 4,
    "teams": {
        "office": {"id": "office", "name": "The office", "description": "Catch the Lunch Thief!",
                   "color": "#4EC1D0", "roles": ["colleague", "snacker"]},
        "thieves": {"id": "thieves", "name": "Thieves", "description": "Get away with the sandwich!",
                    "color": "#D83232", "roles": ["thief", "accomplice"]},
        # the fake role witnesses see on whoever took something at night - thief and Snacker alike
        "raiders": {"id": "raiders", "name": "Fridge Raiders", "description": "Took something from the fridge.",
                    "color": "#B85C00", "roles": ["raider"]},
    },
    "roles": [
        role("colleague", "office", "You win if the Lunch Thief is the one searched in the morning vote.", "a ", default=True),
        role("snacker", "office", "A Colleague who grabs a snack every time they wake. You win if the Lunch Thief is searched.", "the "),
        role("thief", "thieves", "You take the sandwich - now, or at a random later hour. You win if you are not the one searched.", "the ", required=True),
        role("accomplice", "thieves", "Recruited by the thief. You win if the thief is not the one searched - even if you are.", "an "),
        role("raider", "raiders", "You saw this player take something from the fridge tonight. The sandwich? Or just a snack?", "a "),
    ],
    "rolesPreset": roles_preset(),
    "images": {
        "banner": {"url": IMG["banner"]},
        "wallpaper": {"url": IMG["wallpaper"]},
        "colleague": {"url": IMG["colleague"]},
        "thief": {"url": IMG["thief"]},
        "accomplice": {"url": IMG["accomplice"]},
        "snacker": {"url": IMG["snacker"]},
        "raider": {"url": IMG["raider"]},
        "grab": {"url": IMG["grab"]},
        "theft": {"url": IMG["theft"]},
        "knowitall": {"url": IMG["knowitall"]},
        "getaway": {"url": IMG["getaway"]},
        "sleeping": {"url": IMG["sleeping"]},
        "fridge_full": {"url": IMG["fridge_full"]},
        "fridge_empty": {"url": IMG["fridge_empty"]},
        "sandwich": {"url": IMG["sandwich"]},
        **{c: {"url": IMG[c]} for c in CLOCK_IMGS},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
        # the Royal / Hungarian Mafia night background
        "night": {"url": "https://res.cloudinary.com/liars-club/image/upload/images/mafia_hungarian/background_night.png"},
    },
    "strings": {"Default": STRINGS},
    "animations": {
        "winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/lunch_thief/winner.json",
        # Oxygen's die with faces 1-6, never landing: scripts/lunch_thief/gen_lunch_thief_dice.py
        "dice_roll": "https://res.cloudinary.com/liars-club/raw/upload/animations/lunch_thief/dice_roll.json",
        # Team Trivia's (prod) "winner" animation: on everyone who got the hour's question right
        "trivia_win": "https://lottie.host/3cba778c-312b-410c-8240-c9fdc0c4f5ef/Iu7CfEX2Va.json",
        # the know-it-alls: Paperback's "genius" (a boy with a light bulb), not the sandwich winner
        "genius": "https://lottie.host/95889080-c5b7-422d-b11e-f1442f8870d1/WYEWcOsyPf.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "failure": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/failure.mp3",
            "reveal": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/evil_reveal.mp3",
            "secret": "https://res.cloudinary.com/liars-club/video/upload/audio/forsee.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            "dice": "https://res.cloudinary.com/liars-club/video/upload/audio/oxygen/dice_roll.mp3",
            # Royal / Hungarian Mafia: going to night, and the end-of-night ready check
            "go_to_sleep": "https://res.cloudinary.com/liars-club/video/upload/audio/classic_mafia/sounds/night.mp3",
            "wake_up": "https://res.cloudinary.com/liars-club/video/upload/audio/classic_mafia/sounds/gong.mp3",
            # the spoken hour calls: scripts/lunch_thief/gen_lunch_thief_hours.py
            **{f"hour_{h}": f"https://res.cloudinary.com/liars-club/video/upload/audio/lunch_thief/hour_{h}.mp3"
               for h in HOURS},
        }
    },
}

visual_settings = {
    "isCardAnimationsOff": True,
    "backgroundColor": "#FFF6DC",
    "textColor": "#1E2230",
    "borderColor": "#D83232",
}

# ── beforeLoopActions ───────────────────────────────────────────────────────
HOST_SVC = var("host", ifelse(
    X("condition", has(X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
    X("thenValue", one_list(X("arg1", S("getHostPlayerId")))),
    X("elseValue", one_list(C("arg1", "players.0"))),
))

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", length(C("list", "players"))),
    var("currentMinScore", 0),
    var("playAgain", True),
    var("reset", False),
    var("noTrivia", False),
    var("recruitTable", {str(n): k for n, k in RECRUIT_TABLE.items()}),
    var("hourList", HOURS),
    var("thief", ""),
    var("thiefList", []),
    var("others", []),
    var("snacker", ""),
    var("snackerList", []),
    var("recruitQnt", 0),
    var("peekAllowed", False),
    var("roleCardHeaders", []),
    var("roleCardTexts", []),
    var("roleCardImgs", []),
    var("hours", []),
    *[var(f"awake{h}", []) for h in HOURS],
    var("hourOf", {}),
    var("thiefWake", 1),
    var("stolen", False),
    var("theftHour", 1),
    var("witnesses", []),
    var("awakeNow", []),
    var("nAwake", 0),
    var("takers", []),
    var("resultTexts", []),
    var("resultImgs", []),
    var("accomplices", []),
    var("hasAcc", False),
    var("accNames", ""),
    var("afterTexts", []),
    var("afterImgs", []),
    var("afterShow", []),
    var("dayVote", {}),
    var("topVoted", []),
    var("topCount", 0),
    var("voteOf", {}),
    var("voters", []),
    var("choice", []),
    var("peekList", []),
    var("special", []),
    var("triviaQs", []),
    var("triviaTonight", []),
    *[var(f"triviaCorrect{h}", []) for h in HOURS],
    var("knowItAlls", []),
    var("triviaBest", 0),
    var("hourLogs", []),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          X("arg1", S("listToString", X("list", names_of(C("ids", "host"))))))},
)

# Tutorial createMixVote — the validator-approved hoisted form of the enigma
# reference (as shipped in shark/expired/party_crasher/water_fight); "Everybody!" stays literal.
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
            X("condition", has(C("list", "players"), C("element", "voteResult.0"))),
            C("thenValue", "voteResult"),
            X("elseValue", ifelse(
                X("condition", has(C("list", "voteResult"), P("element", "Everybody!"))),
                C("thenValue", "players"),
                P("elseValue", []),
            )),
        )),
        var("tutorial", gt(X("arg1", length(C("list", "learners"))), P("arg2", 0))),
    ],
}

# Trivia or not - the host picks once, before the game (Knockout's Classic/Brawl vote). "No trivia" skips
# every trivia action; the hourly trivia group stays in place so each hour keeps the same 15 s window.
game_mode_vote = act(
    "createVote",
    preset={"type": "target_poll", "terminationCondition": "get_majority", "showResultInRealTime": True,
            "showResultDuration": 2, "showResult": True, "allowRevoting": True},
    cached_={"actors": "host", "title": "gameModeTitle", "question": "gameModeQuestion",
             "targets": "gameModeTargets", "pollVoteTargetsOptions": "gameModeOptions"},
    svc=[var("noTrivia", S("isTargetGotMajority", C("voteResult", "lastActionResult"),
                           C("target", "gameModeTargets.1")))],
)
SKIP_NO_TRIVIA = [cached("noTrivia")]

SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
LAYOUT = act("changeLayout", preset={"type": "ANNULUS"})

before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    # the whole game's trivia, fetched once up front as Team Trivia does (beforeLoopActions)
    act("getTriviaQuestions", preset=TRIVIA_QS, svc=[var("triviaQs", cached("lastActionResult"))]),
    welcome,
    tutorial_vote,
    game_mode_vote,
    LAYOUT,
    SHOW_SCORE,
]

# ── gameLoop ────────────────────────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}
SMART_PLAYERS = {"type": "smart", "qnt": cached("numPlayers")}


def tut(header, text, image=None, duration=14):
    cached_ = {"to": "learners", "header": header, "text": text}
    if image:
        cached_["image"] = image
    return act("createNotification", preset={"duration": duration}, cached_=cached_)


tutorial_group = group("Tutorial", [
    tut("tut1Header", "tut1Text", image="bannerImg"),
    act("createNotification", preset={"duration": 18},
        cached_={"to": "learners", "header": "tut2Header", "image": "clockImgs.2"},
        computed={"text": ifelse(C("condition", "noTrivia"), C("thenValue", "tut2TextNoTrivia"),
                                 C("elseValue", "tut2Text"))}),
    tut("tut3Header", "tut3Text", image="grabImg", duration=22),
    tut("tut4Header", "tut4Text", image="roleImgs.accomplice"),
    tut("tut5Header", "tut5Text", image="emptyImg"),
    tut("tut6Header", "tut6Text", image="bannerImg", duration=10),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

first_round = group("First round", [
    act("startClip", cached_={"title": "clipTitle"}),
], skip=SKIP_AFTER_FIRST_LOOP)

# ── round setup: pick the thief, reset round state ──────────────────────────
round_setup = group("Round setup", [
    act("hideRole", cached_={"to": "players", "from": "players"}),
    # last round's hours were shown to everyone at the reveal: clear them (second score only - the totals
    # stay) before tonight's hours go up, one private display per player
    act("removeScore", preset={"secondScore": True}),
    act("emptyAction", svc=[
        var("thief", S("randomElement", C("list", "players"))),
        var("thiefList", one_list(C("arg1", "thief"))),
        var("others", minus(C("list1", "players"), C("list2", "thiefList"))),
    ]),
    act("emptyAction", svc=[
        var("snacker", S("randomElement", C("list", "others"))),
        var("snackerList", one_list(C("arg1", "snacker"))),
        var("snackerName", name_of(C("id", "snacker"))),
        var("recruitQnt", obj_get("recruitTable", C("value", "numPlayers"), P("defaultValue", 0))),
        var("peekAllowed", gte(C("arg1", "numPlayers"), P("arg2", 5))),
        var("windowSeconds", ifelse(C("condition", "noTrivia"), P("thenValue", NO_TRIVIA_WINDOW_SECONDS),
                                    P("elseValue", WINDOW_SECONDS))),
    ]),
    act("emptyAction", svc=[
        var("roleCardHeaders", []),
        var("roleCardTexts", []),
        var("roleCardImgs", []),
        var("hours", []),
        *[var(f"awake{h}", []) for h in HOURS],
        var("stolen", False),
        var("theftHour", 1),
        var("witnesses", []),
        var("accomplices", []),
        var("afterTexts", []),
        var("afterImgs", []),
        var("afterShow", []),
        var("topVoted", []),
        var("topCount", 0),
        var("emptyDict", S("createDict", P("keys", []), P("values", []))),
    ]),
    act("emptyAction", svc=[
        var("voteOf", cached("emptyDict")),
        *[var(f"triviaCorrect{h}", []) for h in HOURS],
        var("knowItAlls", []),
        var("triviaBest", 0),
        var("hourLogs", []),
    ]),
    # tonight's six trivia questions, one per hour, dealt from the game's bank
    act("emptyAction", svc=[
        var("triviaStart", S("remainder", X("arg1", S("multiply", C("arg1", "gameLoopIndex"), P("arg2", 6))),
                             X("arg2", length(C("list", "triviaQs"))))),
    ]),
    act("emptyAction", svc=[
        var("triviaTonight", S("sublist", C("list", "triviaQs"), C("start", "triviaStart"),
                               X("end", S("add", C("arg1", "triviaStart"), P("arg2", 6))))),
    ]),
])

# Roles onto the cameras (self only), the die roll, and the role card copy - repeatIndex-aligned.
def role_pick(thief_val, snacker_val, colleague_val):
    """thief_val / snacker_val / colleague_val by the role of player p (params named thenValue/elseValue)."""
    return ifelse(C("condition", "pIsThief"), thief_val,
                  X("elseValue", ifelse(C("condition", "pIsSnacker"), snacker_val, colleague_val)))


deal_roles = group("Deal roles and roll", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pIsThief", eq(C("arg1", "p"), C("arg2", "thief"))),
        var("pIsSnacker", eq(C("arg1", "p"), C("arg2", "snacker"))),
        var("pRole", role_pick(P("thenValue", "thief"), P("thenValue", "snacker"), P("elseValue", "colleague"))),
        var("pHour", S("randomElement", C("list", "hourList"))),
    ]),
    act("emptyAction", svc=[
        var("hours", S("append", C("list", "hours"), C("element", "pHour"))),
        *[var(f"awake{h}", ifelse(X("condition", eq(C("arg1", "pHour"), P("arg2", h))),
                                   X("thenValue", S("append", C("list", f"awake{h}"), C("element", "p"))),
                                   C("elseValue", f"awake{h}"))) for h in HOURS],
    ]),
    act("emptyAction", svc=[
        var("roleCardHeaders", S("append", C("list", "roleCardHeaders"), X("element", role_pick(
            C("thenValue", "thiefCardHeader"), C("thenValue", "snackerCardHeader"), C("elseValue", "colleagueCardHeader"))))),
        var("pRoleText", role_pick(C("thenValue", "thiefCardText"), C("thenValue", "snackerCardText"),
                                   C("elseValue", "colleagueCardText"))),
        var("roleCardTexts", S("append", C("list", "roleCardTexts"),
                               X("element", fmt("rollCardFmt", C("arg1", "pRoleText"), C("arg2", "pHour"),
                                                X("arg3", label_of("pHour")))))),
        var("roleCardImgs", S("append", C("list", "roleCardImgs"),
                              X("element", sel_at(C("list", "clockImgs"), X("index", S("dec", C("arg", "pHour"))))))),
    ]),
    act("setRole", cached_={"roleId": "pRole", "playerId": "pList"}),
    act("showRole", cached_={"from": "pList", "to": "pList"}),
], repeat=REPEAT_PLAYERS)

night_setup = group("Night setup", [
    act("emptyAction", svc=[
        var("hourOf", S("createDict", C("keys", "players"), C("values", "hours"))),
        var("thiefWake", obj_get("hourOf", C("value", "thief"), P("defaultValue", 1))),
        var("thiefName", name_of(C("id", "thief"))),
    ]),
])

# Everyone rolls at once: the dice sound, then the tumbling die on every camera. The die never lands -
# cameras are public - so the number itself comes in the private card below.
roll = group("Roll", [
    act("emptyAction", preset={"sounds.list": ["soundboard.dice"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}),
    act("animateBox", preset={"animation": "dice_roll", "delay": DICE_DELAY}, cached_={"userIds": "players"}),
])


def private_cards(name, texts, imgs, duration, header_key=None, headers=None, sound=None, skip=None):
    """One smart-parallel block: players[spaIndex] gets texts[spaIndex] / imgs[spaIndex]."""
    preset = {"duration": duration}
    cached_ = {}
    computed = {
        "to": one_list(X("arg1", player_at(C("index", "spaIndex")))),
        "text": sel_at(C("list", texts), C("index", "spaIndex")),
        "image": sel_at(C("list", imgs), C("index", "spaIndex")),
    }
    if header_key:
        cached_["header"] = header_key
    if headers:
        computed["header"] = sel_at(C("list", headers), C("index", "spaIndex"))
    if sound:
        preset["sounds.list"] = [sound]
        preset["sounds.waitForSoundEnd"] = False
        cached_["playList.0"] = "players"
    return group(name, [
        act("createNotification", preset=preset, cached_=cached_ or None, computed=computed, skip=skip),
    ], parallel=SMART_PLAYERS)


role_cards = private_cards("Role cards", "roleCardTexts", "roleCardImgs", ROLL_CARD_SECONDS,
                           headers="roleCardHeaders", sound="soundboard.secret")

# After the roll card: your rolled hour as your second score, seen by you alone (players kept forgetting
# their hour, 2026-10-20). A second score, not a fake role, so your real role stays on your camera beside it
# (Ankit 2026-10-26). hours[] is players-aligned (Deal roles appends in repeatIndex order).
alarm_badges = group("Alarm on camera", [
    act("updateScore", computed={"scores": score_entry(
        ["list", "score", "secondScore"],
        [X("arg1", one_list(X("arg1", player_at(C("index", "repeatIndex"))))),
         X("arg2", sel_at(C("list", "hours"), C("index", "repeatIndex"))), P("arg3", True)])}),
    act("showScore", preset={"secondScore": True}, cached_={"format": "alarmScoreFmt"},
        computed={"from": one_list(X("arg1", player_at(C("index", "repeatIndex")))),
                  "to": one_list(X("arg1", player_at(C("index", "repeatIndex"))))}),
], repeat=REPEAT_PLAYERS)

# Night background + sound, exactly as Royal Mafia / Hungarian Mafia go to night.
lights_out = group("Lights out", [
    act("changeBackground", preset={"image": "night", "sounds.waitForSoundEnd": True,
                                    "sounds.list": ["soundboard.go_to_sleep"]},
        cached_={"playList.1": "players"}),
    act("createNotification", preset={"duration": 4},
        cached_={"to": "players", "header": "lightsOutHeader", "text": "lightsOutText", "image": "sleepImg"}),
    # everyone alone in a private room all night, so nobody sees who else is up (Royal Mafia's wake-ups)
    act("createIndividualConversationGroups", preset={"video": True, "audio": False, "private": True}),
])


# ── the night, hour by hour ─────────────────────────────────────────────────
# EVERY hour - occupied or not - runs the same timeline, so nobody can tell from the clock or the UI who
# is awake (Ankit 2026-10-11):
#   the spoken hour call -> the arrival card for whoever is awake (a plain wait otherwise) -> a 15 s window
#   -> a trivia animation on everyone who got it right -> the result cards for whoever is awake.
# The window is two Royal-Mafia-style independent parallel blocks running side by side, both 15 s: the
# trivia question for every player, and the real choice (the thief's take-or-wait, a lone colleague's
# peek) for whoever has one. Both private.
LETTER_OPTS = [{"icon": f"https://res.cloudinary.com/liars-club/image/upload/icons/letter_{c}.svg",
                "backgroundColor": bg, "boxIconColor": bg, "textColor": "black", "widgetIconColor": "black"}
               for c, bg in zip("abcd", ("#93c47d", "#b6d7a8", "#e1f2fb", "#e9da94"))]   # Team Trivia's A-D


def private_vote():
    return {"terminationCondition": "time", "duration": WINDOW_SECONDS, "showResultInRealTime": False,
            "showResultDuration": 0, "showResultDelay": 0, "private": True, "oneClick": True,
            "allowRevoting": True, "answersQuantity": 1}


def choice_vote():
    """The thief's take-or-wait and the peek, closing on the click. Its cap is the window itself
    (cached windowSeconds), so a dithering thief can never make their hour longer than anyone else's."""
    return {"terminationCondition": "get_all_votes", "showResultInRealTime": False,
            "showResultDuration": 0, "showResultDelay": 0, "private": True, "oneClick": True, "answersQuantity": 1}


def hour_groups(h):
    last = h == HOURS[-1]
    start = group(f"Hour {h}", [
        # "One a.m." ... "Six a.m." to everyone, awake or not: where we are in the night
        act("emptyAction", preset={"sounds.list": [f"soundboard.hour_{h}"], "sounds.waitForSoundEnd": True},
            cached_={"playList.0": "players"}),
        act("emptyAction", svc=[
            var("thiefHere", AND(X("arg1", NOT(C("arg", "stolen"))), X("arg2", eq(C("arg1", "thiefWake"), P("arg2", h))))),
            var("thiefDecides", False if last else cached("thiefHere")),
            var("waited", False),
            var("peeked", False),
            var("peekTarget", cached("thief")),
            var("peekLabel", ""),
        ]),
        act("emptyAction", svc=[
            # the thief joins their rolled hour, and any later hour they backed off to
            var("awakeNow", S("concat", X("arg1", minus(C("list1", f"awake{h}"), C("list2", "thiefList"))),
                              X("arg2", ifelse(C("condition", "thiefHere"), C("thenValue", "thiefList"),
                                               P("elseValue", []))))),
            var("nAwake", length(C("list", "awakeNow"))),
            var("hourOn", gt(C("arg1", "nAwake"), P("arg2", 0))),
            var("inRoom", gt(C("arg1", "nAwake"), P("arg2", 1))),
            var("snackerHere", has(C("list", "awakeNow"), C("element", "snacker"))),
        ]),
        act("emptyAction", svc=[
            var("companyLine", ifelse(C("condition", "inRoom"),
                                      X("thenValue", fmt("companyFmt", X("arg1", readable_names(C("ids", "awakeNow"))))),
                                      C("elseValue", "aloneLine"))),
            var("arrivalText", fmt("arrivalFmt", C("arg1", hour_label(h)), C("arg2", "companyLine"),
                                   X("arg3", ifelse(C("condition", "stolen"), C("thenValue", "goneLine"),
                                                    C("elseValue", "fullLine"))))),
            var("arrivalImg", ifelse(C("condition", "stolen"), C("thenValue", "emptyImg"), C("elseValue", "fullImg"))),
            # a lone colleague may peek at one roll
            var("lone", AND(C("arg1", "peekAllowed"), X("arg2", eq(C("arg1", "nAwake"), P("arg2", 1))),
                            X("arg3", NOT(C("arg", "thiefHere"))))),
            var("peeker", sel_at(X("list", S("append", C("list", "awakeNow"), C("element", "thief"))), P("index", 0))),
            var("peekerList", one_list(C("arg1", "peeker"))),
            var("peekTargets", minus(C("list1", "players"), C("list2", "peekerList"))),
        ]),
        # this hour's question, read the way Team Trivia reads it: the object first, then its fields
        act("emptyAction", svc=[var("tq", sel_at(C("list", "triviaTonight"), P("index", h - 1)))]),
        act("emptyAction", svc=[
            var("triviaRight", sel_at(C("list", "tq.options"), C("index", "tq.answer"))),
            var("triviaLooks", S("createDict", C("keys", "tq.options"), P("values", LETTER_OPTS))),
        ]),
    ])
    arrive = group(f"Hour {h} kitchen", [
        act("createConversationGroup", skip=[NOT(C("arg", "inRoom"))],
            # see each other, can't hear each other - the Royal Mafia night room
            preset={"video": True, "audio": False, "private": True},
            cached_={"members": "awakeNow", "indicator": "nightIndicator"},
            svc=[var("hourRoom", cached("lastActionId"))]),
        act("createNotification",
            preset={"duration": ARRIVE_SECONDS, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached_={"to": "awakeNow", "playList.0": "awakeNow", "text": "arrivalText", "image": "arrivalImg"},
            computed={"header": fmt("nightHeaderFmt", C("arg1", hour_label(h)))}),
    ], skip=[NOT(C("arg", "hourOn"))])
    arrive_pad = group(f"Hour {h} empty kitchen", [
        act("emptyAction", preset={"delay": ARRIVE_SECONDS}),
    ], skip=[cached("hourOn")])
    # the 15 s window: two independent parallel blocks, as Royal Mafia runs its night roles
    trivia = group(f"Hour {h} trivia", [
        act("createVote", skip=SKIP_NO_TRIVIA,
            preset={"type": "target_poll", "suppressHistory": True, **private_vote()},
            cached_={"actors": "players", "title": "triviaTitle", "question": "tq.question", "targets": "tq.options",
                     "pollVoteTargetsOptions": "triviaLooks"},
            svc=[var(f"triviaCorrect{h}", S("getVotersByAnswer", C("voteResult", "lastActionResult"),
                                            C("answer", "triviaRight")))]),
        # no trivia: the window still lasts 15 s, or the hour's length would show whether anyone had a choice
        act("emptyAction", skip=[NOT(C("arg", "noTrivia"))], preset={"delay": NO_TRIVIA_WINDOW_SECONDS}),
    ], parallel={"type": "independent"})
    choices = group(f"Hour {h} choices", [
        act("createVote", skip=[NOT(C("arg", "thiefDecides"))],
            preset={"type": "target_poll", **choice_vote()},
            cached_={"actors": "thiefList", "targets": "choiceTargets", "pollVoteTargetsOptions": "choiceOptions",
                     "title": "choiceTitle", "duration": "windowSeconds"},
            computed={"question": fmt("choiceFmt", C("arg1", hour_label(h)))},
            svc=[var("choice", cached("lastActionResult.voteResult")),
                 var("waited", has(C("list", "choice"), P("element", WAIT)))]),
        act("createVote", skip=[NOT(C("arg", "lone"))],
            preset={"type": "target_point", **choice_vote()},
            cached_={"actors": "peekerList", "targets": "peekTargets", "title": "peekTitle", "question": "peekQuestion",
                     "duration": "windowSeconds"},
            svc=[
                var("peekList", cached("lastActionResult.voteResult")),
                var("peeked", not_empty("peekList")),
                var("peekTarget", sel_at(X("list", S("append", C("list", "peekList"), C("element", "peeker"))),
                                         P("index", 0))),
                var("peekHour", obj_get("hourOf", C("value", "peekTarget"), P("defaultValue", 1))),
                var("peekIndex", S("dec", C("arg", "peekHour"))),
                var("peekLabel", sel_at(C("list", "hourLabels"), C("index", "peekIndex"))),
                var("peekImg", sel_at(C("list", "clockImgs"), C("index", "peekIndex"))),
            ]),
    ], parallel={"type": "independent", "isLast": True})
    after = group(f"Hour {h} after the choice", [
        # Team Trivia's winner animation on everyone who got the question right - no sound
        act("emptyAction", skip=[cached("noTrivia"), is_empty(f"triviaCorrect{h}")]),
        act("animateBox", skip=[S("isPrevActionSkipped")], preset={"animation": "trivia_win", "delay": 2},
            cached_={"userIds": f"triviaCorrect{h}"}),
        # the right answer, for everyone at once (players asked, 2026-10-19), so it gives nobody away
        act("createNotification", skip=SKIP_NO_TRIVIA, preset={"duration": TRIVIA_ANSWER_SECONDS},
            cached_={"to": "players", "header": "tq.question"},
            computed={"text": fmt("triviaAnswerFmt", C("arg1", "triviaRight"))}),
        act("emptyAction", svc=[
            var("tookNow", AND(C("arg1", "thiefHere"), X("arg2", NOT(C("arg", "waited"))))),
            var("stolen", OR(C("arg1", "stolen"), C("arg2", "tookNow"))),
            var("theftHour", ifelse(C("condition", "tookNow"), P("thenValue", h), C("elseValue", "theftHour"))),
            var("witnesses", ifelse(C("condition", "tookNow"),
                                    X("thenValue", minus(C("list1", "awakeNow"), C("list2", "thiefList"))),
                                    C("elseValue", "witnesses"))),
            var("takers", S("concat", X("arg1", ifelse(C("condition", "tookNow"), C("thenValue", "thiefList"),
                                                       P("elseValue", []))),
                            X("arg2", ifelse(C("condition", "snackerHere"), C("thenValue", "snackerList"),
                                             P("elseValue", []))))),
            var("snackerWatchers", minus(C("list1", "awakeNow"), C("list2", "snackerList"))),
            var("doneNow", minus(C("list1", "awakeNow"),
                                 X("list2", ifelse(C("condition", "waited"), C("thenValue", "thiefList"),
                                                   P("elseValue", []))))),
        ]),
        # the room sees each taker as a Fridge Raider on camera - the thief and the Snacker look the same
        act("showFakeRole", skip=[NOT(C("arg", "tookNow")), is_empty("witnesses")],
            preset={"roleId": "raider"}, cached_={"from": "thiefList", "to": "witnesses"}),
        act("showFakeRole", skip=[NOT(C("arg", "snackerHere")), is_empty("snackerWatchers")],
            preset={"roleId": "raider"}, cached_={"from": "snackerList", "to": "snackerWatchers"}),
        *([] if last else [act("emptyAction", skip=[NOT(C("arg", "waited"))], svc=[
            var("thiefWake", S("randomElement", P("list", HOURS[h:]))),
        ]),
            # the thief's own alarm moves to the new hour (their second score - only they see it)
            act("updateScore", skip=[NOT(C("arg", "waited"))], computed={"scores": score_entry(
                ["list", "score", "secondScore"], [C("arg1", "thiefList"), C("arg2", "thiefWake"), P("arg3", True)])}),
        ]),
        act("emptyAction", svc=[
            var("newWakeLabel", label_of("thiefWake")),
            var("peekLine", ifelse(C("condition", "peeked"),
                                   X("thenValue", fmt("peekLineFmt", X("arg1", name_of(C("id", "peekTarget"))),
                                                      C("arg2", "peekLabel"))),
                                   P("elseValue", ""))),
            var("resultTexts", []),
            var("resultImgs", []),
        ]),
        # this hour's line for the end-of-round summary: who was up, and what happened
        act("emptyAction", svc=[
            var("logWho", ifelse(C("condition", "hourOn"), X("thenValue", readable_names(C("ids", "awakeNow"))),
                                 C("elseValue", "nobodyAwake"))),
            var("logThief", ifelse(C("condition", "tookNow"), X("thenValue", fmt("logTookFmt", C("arg1", "thiefName"))),
                                   X("elseValue", ifelse(X("condition", AND(C("arg1", "thiefHere"), C("arg2", "waited"))),
                                                         X("thenValue", fmt("logWaitFmt", C("arg1", "thiefName"),
                                                                            C("arg2", "newWakeLabel"))),
                                                         P("elseValue", ""))))),
            var("logSnack", ifelse(C("condition", "snackerHere"),
                                   X("thenValue", fmt("logSnackFmt", C("arg1", "snackerName"))), P("elseValue", ""))),
            var("logPeek", ifelse(C("condition", "peeked"),
                                  X("thenValue", fmt("logPeekFmt", X("arg1", name_of(C("id", "peeker"))),
                                                     X("arg2", name_of(C("id", "peekTarget"))))),
                                  P("elseValue", ""))),
        ]),
        act("emptyAction", svc=[
            var("hourLogs", S("append", C("list", "hourLogs"), X("element", fmt(
                "hourLineFmt", C("arg1", hour_label(h)), C("arg2", "logWho"), C("arg3", "logThief"),
                C("arg4", "logSnack"), C("arg5", "logPeek"))))),
        ]),
    ])
    # each awake person's result, awakeNow-aligned; the thief's take reads exactly like the Snacker's
    results_prep = group(f"Hour {h} results", [
        act("emptyAction", svc=[
            var("q", sel_at(C("list", "awakeNow"), C("index", "repeatIndex"))),
            var("qList", one_list(C("arg1", "q"))),
            var("qIsThief", eq(C("arg1", "q"), C("arg2", "thief"))),
            var("qIsSnacker", eq(C("arg1", "q"), C("arg2", "snacker"))),
            var("seenTakers", minus(C("list1", "takers"), C("list2", "qList"))),
            var("sawSomeone", not_empty("seenTakers")),
        ]),
        act("emptyAction", svc=[
            var("selfLine", ifelse(C("condition", "qIsThief"),
                                   X("thenValue", ifelse(C("condition", "tookNow"), C("thenValue", "youTookLine"),
                                                         X("elseValue", fmt("youWaitFmt", C("arg1", "newWakeLabel"))))),
                                   X("elseValue", ifelse(C("condition", "qIsSnacker"), C("thenValue", "youSnackLine"),
                                                         P("elseValue", ""))))),
            var("sawLine", ifelse(C("condition", "sawSomeone"),
                                  X("thenValue", fmt("sawTakeFmt", X("arg1", readable_names(C("ids", "seenTakers"))))),
                                  C("elseValue", "nobodyTookLine"))),
            # (only a lone colleague can peek, so the peek line only ever lands on their card)
            var("resultTexts", S("append", C("list", "resultTexts"),
                                 X("element", S("formatString", P("format", "($1)($2)($3)"),
                                                C("arg1", "selfLine"), C("arg2", "sawLine"), C("arg3", "peekLine"))))),
            var("resultImgs", S("append", C("list", "resultImgs"), X("element", ifelse(
                C("condition", "sawSomeone"), C("thenValue", "grabImg"),
                X("elseValue", ifelse(X("condition", AND(C("arg1", "qIsThief"), C("arg2", "tookNow"))),
                                      C("thenValue", "sandwichImg"),
                                      X("elseValue", ifelse(C("condition", "qIsSnacker"),
                                                            C("thenValue", "roleImgs.snacker"),
                                                            X("elseValue", ifelse(C("condition", "peeked"),
                                                                                  C("thenValue", "peekImg"),
                                                                                  C("elseValue", "sleepImg"))))))))))),
        ]),
    ], skip=[NOT(C("arg", "hourOn"))], repeat={"qnt": cached("nAwake")})
    results = group(f"Hour {h} result cards", [
        act("createNotification", skip=[NOT(C("arg", "hourOn"))],
            preset={"duration": RESULT_SECONDS},
            computed={
                "header": fmt("nightHeaderFmt", C("arg1", hour_label(h))),
                "to": one_list(X("arg1", sel_at(C("list", "awakeNow"), C("index", "spaIndex")))),
                "text": sel_at(C("list", "resultTexts"), C("index", "spaIndex")),
                "image": sel_at(C("list", "resultImgs"), C("index", "spaIndex")),
            }),
    ], parallel={"type": "smart", "qnt": S("maxValue", X("list", S("createList", C("arg1", "nAwake"), P("arg2", 1))))})
    results_pad = group(f"Hour {h} quiet", [
        act("emptyAction", preset={"delay": RESULT_SECONDS}),
    ], skip=[cached("hourOn")])
    # each of them back into a room of their own: destroying the shared room alone sends its members to the
    # main call, where they would keep seeing each other all night (Ankit's prod test 2026-10-11)
    solo_again = group(f"Hour {h} back to own rooms", [
        act("createConversationGroup", skip=[NOT(C("arg", "inRoom"))],
            preset={"video": True, "audio": False, "private": True},
            cached_={"indicator": "nightIndicator"},
            computed={"members": one_list(X("arg1", sel_at(C("list", "awakeNow"), C("index", "spaIndex"))))}),
    ], parallel={"type": "smart", "qnt": S("maxValue", X("list", S("createList", C("arg1", "nAwake"), P("arg2", 1))))})
    close = group(f"Hour {h} back to sleep", [
        # then close only this hour's shared room (now empty); the solo rooms stay until morning
        act("destroyConversationGroup", cached_={"id": "hourRoom"}),
    ], skip=[NOT(C("arg", "inRoom"))])
    return [start, arrive, arrive_pad, trivia, choices, after, results_prep, results, results_pad, solo_again,
            close]


night = []
for h in HOURS:
    night += hour_groups(h)

# ── after 6 a.m.: the thief recruits ────────────────────────────────────────
recruit_1 = group("Recruit an accomplice", [
    act("createVote",
        preset={"type": "target_point", "terminationCondition": "get_all_votes",
                "showResultInRealTime": False, "showResultDuration": 0, "showResultDelay": 0,
                "private": True, "oneClick": True, "answersQuantity": 1, "allowFewerAnswers": False,
                "sounds.list": ["soundboard.secret"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "thiefList", "targets": "others", "playList.1": "thiefList",
                 "title": "recruitTitle", "question": "recruitQuestion"},
        computed={"duration": connected_duration("thief", RECRUIT_SECONDS)},
        post="randomSelectForOneAnswerTargetVote",
        svc=[
            var("acc1List", cached("lastActionResult")),
            var("acc1", sel_at(X("list", S("append", C("list", "acc1List"),
                                           X("element", S("randomElement", C("list", "others"))))),
                               P("index", 0))),
            var("accomplices", S("append", C("list", "accomplices"), C("element", "acc1"))),
        ]),
], skip=[eq(C("arg1", "recruitQnt"), P("arg2", 0))])

# Accomplices switch sides. The thief and the accomplices all see each other's real role (Ankit 2026-10-21:
# no more blind accomplice at 7 players). hideRole first clears any fake role (Fridge Raider).
accomplices_set = group("Accomplices switch sides", [
    act("setRole", preset={"roleId": "accomplice"}, cached_={"playerId": "accomplices"}),
    act("emptyAction", svc=[var("thieves", S("concat", C("arg1", "thiefList"), C("arg2", "accomplices")))]),
    act("hideRole", cached_={"from": "thieves", "to": "thieves"}),
    act("showRole", cached_={"from": "thieves", "to": "thieves"}),
], skip=[is_empty("accomplices")])

acc_names = group("Accomplice names", [
    act("emptyAction", svc=[
        var("hasAcc", not_empty("accomplices")),
        var("accNames", names_or_nobody("accomplices")),
    ]),
])

# Always runs (even with no accomplices) so afterShow has one entry per player.
after_prep = group("Prepare after-hours cards", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pList", one_list(C("arg1", "p"))),
        var("pIsThief", eq(C("arg1", "p"), C("arg2", "thief"))),
        var("pIsAcc", has(C("list", "accomplices"), C("element", "p"))),
        var("partners", minus(C("list1", "accomplices"), C("list2", "pList"))),
        var("partnerLine", ifelse(X("condition", not_empty("partners")),
                                  X("thenValue", fmt("partnerFmt", X("arg1", readable_names(C("ids", "partners"))))),
                                  P("elseValue", ""))),
        var("accText", fmt("accKnowFmt", C("arg1", "thiefName"), C("arg2", "partnerLine"))),
        var("thiefAfterText", fmt("thiefAfterFmt", C("arg1", "accNames"))),
        var("afterTexts", S("append", C("list", "afterTexts"),
                            X("element", ifelse(C("condition", "pIsThief"), C("thenValue", "thiefAfterText"),
                                                C("elseValue", "accText"))))),
        var("afterImgs", S("append", C("list", "afterImgs"),
                           X("element", ifelse(C("condition", "pIsThief"), C("thenValue", "getawayImg"),
                                               C("elseValue", "roleImgs.accomplice"))))),
        var("pThiefShow", AND(C("arg1", "pIsThief"), C("arg2", "hasAcc"))),
        var("afterShow", S("append", C("list", "afterShow"),
                           X("element", OR(C("arg1", "pThiefShow"), C("arg2", "pIsAcc"))))),
    ]),
], repeat=REPEAT_PLAYERS)

after_hours = group("After hours", [
    act("createNotification",
        skip=[NOT(X("arg", sel_at(C("list", "afterShow"), C("index", "spaIndex"))))],
        preset={"duration": 9},
        cached_={"header": "afterHeader"},
        computed={
            "to": one_list(X("arg1", player_at(C("index", "spaIndex")))),
            "text": sel_at(C("list", "afterTexts"), C("index", "spaIndex")),
            "image": sel_at(C("list", "afterImgs"), C("index", "spaIndex")),
        }),
], parallel=SMART_PLAYERS)

# ── the day: 3 minutes of talk, then one vote ────────────────────────────────────
# End of the night, as in Royal Mafia: everyone gets a moment to get their story straight, and the day
# starts once two-thirds click Ready (30 s cap). Then back to the office wallpaper.
morning = group("Morning", [
    act("createConfirmation",
        preset={"passCriterion": "two-thirds", "timer": 30, "sounds.waitForSoundEnd": True,
                "sounds.list": ["soundboard.wake_up"], "backgroundColor": "#003366", "textColor": "white",
                "borderColor": "white"},
        cached_={"actors": "players", "playList.1": "players", "header": "readyHeader", "text": "readyText"}),
    act("destroyConversationGroups"),
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("createNotification",
        preset={"duration": 6, "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"to": "players", "playList.0": "players", "header": "morningHeader",
                 "text": "morningText", "image": "emptyImg"}),
])

meeting = group("Morning meeting", [
    act("createConversationGroup",
        preset={"video": True, "audio": True, "private": False, "isVideoForAll": False},
        cached_={"members": "players", "indicator": "talkIndicator"}),
    act("createVote",
        preset={"type": "target_poll", "terminationCondition": "get_needed_votes", "duration": TALK_SECONDS,
                "showResultInRealTime": True, "showResultDuration": 0, "showResultDelay": 0,
                "oneClick": True},
        cached_={"actors": "players", "targets": "voteNowTargets", "pollVoteTargetsOptions": "voteNowOptions",
                 "title": "talkTitle", "question": "talkQuestion"},
        computed={"neededVotes": S("integerDivide", X("arg1", S("inc", C("arg", "numPlayers"))), P("arg2", 2))}),
    act("destroyConversationGroups"),
])

day_vote = group("The vote", [
    act("createVote",
        preset={"type": "target_point", "terminationCondition": "time", "duration": DAY_VOTE_SECONDS,
                "showResultInRealTime": False, "showResultDuration": DAY_RESULT_SECONDS, "showResultDelay": 0,
                "oneClick": True, "answersQuantity": 1, "allowFewerAnswers": False,
                # open the full 30 s, so a mis-click can be changed until the timer runs out (players asked, 2026-10-19)
                "allowRevoting": True,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "players", "targets": "players", "title": "dayTitle", "question": "dayQuestion",
                 "playList.1": "players"},
        svc=[var("dayVote", cached("lastActionResult"))]),
])

# Most-voted player(s) — ties keep everyone tied (rulebook: all their cards are revealed).
tally = group("Count the votes", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("votersOfP", S("getVotersByAnswer", C("voteResult", "dayVote"), C("answer", "p"))),
        var("votesFor", length(C("list", "votersOfP"))),
        var("isNewTop", gt(C("arg1", "votesFor"), C("arg2", "topCount"))),
        var("isTie", AND(X("arg1", eq(C("arg1", "votesFor"), C("arg2", "topCount"))),
                         X("arg2", gt(C("arg1", "votesFor"), P("arg2", 0))))),
    ]),
    act("emptyAction", svc=[
        var("topVoted", ifelse(C("condition", "isNewTop"),
                               X("thenValue", one_list(C("arg1", "p"))),
                               X("elseValue", ifelse(C("condition", "isTie"),
                                                     X("thenValue", S("append", C("list", "topVoted"), C("element", "p"))),
                                                     C("elseValue", "topVoted"))))),
        var("topCount", ifelse(C("condition", "isNewTop"), C("thenValue", "votesFor"), C("elseValue", "topCount"))),
    ]),
    # voter -> the player they pointed at, for the one-arrow-at-a-time reveal
    act("emptyAction", skip=[eq(C("arg1", "votesFor"), P("arg2", 0))], svc=[
        var("voteOf", S("setCachedObjectFieldsValues", P("objectName", "voteOf"), C("fieldsNames", "votersOfP"),
                        X("values", S("createItemList", X("length", length(C("list", "votersOfP"))),
                                      C("item", "p"))))),
    ]),
], repeat=REPEAT_PLAYERS)

outcome = group("Outcome", [
    # a search needs at least 2 votes - or a circle of one vote each would search everybody and always
    # catch the thief (Ankit 2026-10-20). Below that, nobody is searched and the thief walks.
    act("emptyAction", svc=[
        var("topVoted", ifelse(X("condition", gte(C("arg1", "topCount"), P("arg2", MIN_SEARCH_VOTES))),
                               C("thenValue", "topVoted"), P("elseValue", []))),
    ]),
    act("emptyAction", svc=[
        var("thiefCaught", has(C("list", "topVoted"), C("element", "thief"))),
        var("colleagues", minus(C("list1", "others"), C("list2", "accomplices"))),
        var("thieves", S("concat", C("arg1", "thiefList"), C("arg2", "accomplices"))),
    ]),
    act("emptyAction", svc=[
        var("winners", ifelse(C("condition", "thiefCaught"), C("thenValue", "colleagues"), C("elseValue", "thieves"))),
        var("voters", S("getObjectKeys", C("obj", "voteOf"))),
        var("topNames", names_or_nobody("topVoted")),
        var("accNames", names_or_nobody("accomplices")),
    ]),
])

# The end-of-round summary (Ankit 2026-10-11): the night hour by hour, then who was who - after the role
# reveal and the scores, before the play-again vote.
summary = group("Round summary", [
    act("createNotification",
        preset={"duration": 15},
        cached_={"to": "players"},
        computed={
            "header": ifelse(C("condition", "thiefCaught"), C("thenValue", "summaryCaughtHeader"),
                             C("elseValue", "summaryEscapedHeader")),
            "image": ifelse(C("condition", "thiefCaught"), C("thenValue", "theftImg"),
                            C("elseValue", "getawayImg")),
            "text": fmt("summaryFmt",
                        X("arg1", S("listToString", C("list", "hourLogs"), P("readable", False),
                                    P("delimiter", "<br/>"))),
                        C("arg2", "thiefName"), C("arg3", "snackerName"), C("arg4", "accNames"),
                        C("arg5", "topNames")),
        }),
])


# The votes first, ONE arrow per voter in seat order (the order must not hint at roles), then the roles
# group by group - the Thief, any accomplices, the colleagues - each with its own sound (Ankit 2026-10-11).
# drawArrows takes a whole-number duration and is followed by a delay, as in Mafia Shootout: a 1.5 s
# duration hung the game on the first arrow; the 1 s arrow alone paces it (Ankit: no extra delay). No
# summary notification: createVote already logs the votes.
vote_arrows = group("Vote arrows", [
    act("emptyAction", svc=[
        var("voter", player_at(C("index", "repeatIndex"))),
        var("voted", has(C("list", "voters"), C("element", "voter"))),
        var("votedFor", obj_get("voteOf", C("value", "voter"), C("defaultValue", "voter"))),
    ]),
    act("drawArrows", skip=[NOT(C("arg", "voted"))], preset={"duration": ARROW_SECONDS},
        computed={"arrows": S("createDict", X("keys", one_list(C("arg1", "voter"))),
                              X("values", one_list(X("arg1", one_list(C("arg1", "votedFor"))))))}),
], repeat=REPEAT_PLAYERS)


def reveal_group(name, members, sound, skip=None):
    return group(name, [
        act("showRole", cached_={"to": "players", "from": members}),
        act("emptyAction", preset={"sounds.list": [sound], "sounds.waitForSoundEnd": False},
            cached_={"playList.0": "players"}),
    ], skip=skip)


# the round is over: everyone's alarm hour goes up on every camera (hidden again at the next Round setup)
reveal_alarms = group("Reveal the alarms", [
    act("showScore", preset={"secondScore": True}, cached_={"from": "players", "to": "players",
                                                             "format": "alarmScoreFmt"}),
])

reveals = [vote_arrows,
           reveal_group("Reveal the Thief", "thiefList", "soundboard.reveal"),
           reveal_group("Reveal the accomplices", "accomplices", "soundboard.secret", skip=[is_empty("accomplices")]),
           reveal_group("Reveal the colleagues", "colleagues", "soundboard.reminder"),
           reveal_alarms]

# No outcome notification here (Ankit 2026-10-11): the round summary after the scores says it all.
reveal = group("Reveal", [
    act("updateScore", skip=[NOT(C("arg", "thiefCaught"))],
        computed={"scores": score_entry(["list", "delta"], [C("arg1", "colleagues"), P("arg2", 2)])}),
    act("updateScore", skip=[cached("thiefCaught")],
        computed={"scores": score_entry(["list", "delta"], [C("arg1", "thiefList"), P("arg2", 3)])}),
    act("updateScore", skip=[cached("thiefCaught"), is_empty("accomplices")],
        computed={"scores": score_entry(["list", "delta"], [C("arg1", "accomplices"), P("arg2", 2)])}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "winners", "playList.0": "players"}),
    act("emptyAction", preset={"delay": 3}, svc=[var("currentMinScore", S("getMinCurrentScore"))]),
])

# ── the office know-it-alls: whoever got the most of the night's 6 trivia questions right ──
# +1 point each, a sound and the winner animation on their cameras, one line naming them (Ankit
# 2026-10-11). Celebrated as the morning starts, before the meeting; skipped if nobody got one right.
trivia_tally = group("Trivia: tally", [
    act("emptyAction", svc=[
        var("p", player_at(C("index", "repeatIndex"))),
        var("pRight", 0),
    ]),
    # one hour per action: each adds to the total the previous one wrote
    *[act("emptyAction", svc=[
        var("pRight", S("add", C("arg1", "pRight"), X("arg2", ifelse(
            X("condition", has(C("list", f"triviaCorrect{h}"), C("element", "p"))),
            P("thenValue", 1), P("elseValue", 0))))),
    ]) for h in HOURS],
    act("emptyAction", svc=[
        var("isNewBest", gt(C("arg1", "pRight"), C("arg2", "triviaBest"))),
        var("isTieBest", AND(X("arg1", eq(C("arg1", "pRight"), C("arg2", "triviaBest"))),
                             X("arg2", gt(C("arg1", "pRight"), P("arg2", 0))))),
    ]),
    act("emptyAction", svc=[
        var("knowItAlls", ifelse(C("condition", "isNewBest"), X("thenValue", one_list(C("arg1", "p"))),
                                 X("elseValue", ifelse(C("condition", "isTieBest"),
                                                       X("thenValue", S("append", C("list", "knowItAlls"),
                                                                        C("element", "p"))),
                                                       C("elseValue", "knowItAlls"))))),
        var("triviaBest", ifelse(C("condition", "isNewBest"), C("thenValue", "pRight"), C("elseValue", "triviaBest"))),
    ]),
], skip=SKIP_NO_TRIVIA, repeat=REPEAT_PLAYERS)

know_it_alls = group("The office know-it-alls", [
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "knowItAlls"), P("arg2", 1)])}),
    act("emptyAction", preset={"sounds.list": ["soundboard.success"], "sounds.waitForSoundEnd": False},
        cached_={"playList.0": "players"}),
    act("animateBox", preset={"animation": "genius", "delay": 1}, cached_={"userIds": "knowItAlls"}),
    act("createNotification", preset={"duration": 6},
        cached_={"to": "players", "header": "knowItAllHeader", "image": "knowItAllImg"},
        computed={"text": fmt("knowItAllFmt", X("arg1", readable_names(C("ids", "knowItAlls"))),
                              C("arg2", "triviaBest"))}),
], skip=[cached("noTrivia"), is_empty("knowItAlls")])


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
    deal_roles,
    night_setup,
    roll,
    role_cards,
    alarm_badges,
    lights_out,
    *night,
    recruit_1,
    accomplices_set,
    acc_names,
    after_prep,
    after_hours,
    morning,
    trivia_tally,
    know_it_alls,
    meeting,
    day_vote,
    tally,
    outcome,
    *reveals,
    reveal,
    summary,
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
    act("setRole", preset={"roleId": "colleague"}, computed={"playerId": one_list(C("arg1", "newPlayer"))}),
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
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes;", len(STRINGS), "strings keys")
