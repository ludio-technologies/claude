#!/usr/bin/env python3
"""Build game_jsons/ousted.json - Ousted (ex-Hostile Takeover), a Coup retheme.

3-6 players, fixed roster. Everyone holds 2 secret exec cards and 2 coins (main score), plus one copy of
each RESPONSE card: Allow, Challenge, Block as CFO / Counsel / Auditor / Headhunter.
One gameLoop iteration = one round; the nested [] loop is one turn per iteration.

The board (Ankit 2026-10-10, third pass) is 2 x 4 and on screen all game:

  INCOME  AID      TAX       HIT
  AUDIT   RESHUFFLE TAKEOVER  OUSTED (lost execs, face up, inspectable)

  * Your turn: click a move (no pulse). Only affordable moves are clickable (Hit 3 coins, Takeover 7,
    10+ coins forces a Takeover); claims you can't back up are always clickable. The clicked deck is
    outlined red and labelled with your name; a target is picked at the cameras (createCardVote).
  * Responses are cards, not board clicks: everyone who may respond plays ONE response card at the same
    time (a smart-parallel block of playCards, 15 s) onto their own video box, so the table sees who did
    what. Only the responses legal for that player are playable (a Block on a hit or audit is the
    target's alone; Aid can be blocked by anyone), but a legal Block never needs the exec - blocks can be
    bluffed. The window ends when everyone has played (Allow ends it early) or time runs out (= Allow).
    If several players challenge (or block), the first to play counts. The cards go back to the hands
    before the next window and at the end of the turn.
  * A proved claim is shown in the claimer's video box (the real exec, face up), then goes back into the
    Boardroom and the owner draws a fresh one.
  * Each move / challenge / block / proof / bluff / lost exec / ousting has its own sound and animation
    (scripts/ousted/gen_ousted_media.py). Most text is isAnnounceOnly; only a challenge's outcome pops up.

Your move card is also dealt from a hidden pool into your video box for your turn, then put back.

Bots move (a random legal move), pick targets, respond (aiBotContext on the response card) and choose execs
to lose / keep (aiBotContext on the reshuffle).

  python3 scripts/ousted/gen_ousted.py
  python3 documentation/validate_game_json.py game_jsons/ousted.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
IMG = json.load(open(os.path.join(HERE, "ousted_images.json")))
CARDS = json.load(open(os.path.join(REPO, "game_jsons", "ousted_cards.json")))
OUT = os.path.join(REPO, "game_jsons", "ousted.json")

ACTION_SECONDS = 45      # Ankit 2026-10-10
TARGET_SECONDS = 20
REACT_SECONDS = 15       # every response window (Ankit 2026-10-10)
LOSE_SECONDS = 20
EXCHANGE_SECONDS = 30
# Bots make two smart decisions: the response card and the reshuffle pick. DeepSeek-v4-pro (the batch default)
# reasons slowly; a fast non-thinking model, like Knockout / Lucky Letters.
AI_MODEL = "xiaomi/mimo-v2.6-flash"
AI_VISION_MODEL = "xiaomi/mimo-v2.6-pro"
AI_SUMMARY = ("Ousted is the card game Coup. Each player holds 2 secret exec cards: CFO (Tax: +3 coins; blocks "
              "Aid), Fixer (Hit: pay 3, a rival loses an exec), Auditor (Audit: take 2 coins from a rival; blocks "
              "an audit), Headhunter (Reshuffle; blocks an audit) and Counsel (blocks a hit). There are 3 copies "
              "of each exec. Anyone may claim any exec, true or not. A challenged claim that is true costs the "
              "challenger an exec; a bluff costs the bluffer an exec. Lose both execs and you are ousted.")
AI_REACT_GOAL = ("Play one response card. Play ALLOW most of the time. CHALLENGE only when the claim is probably a "
                 "bluff - for example you hold 2 copies of that exec yourself, or copies of it are already on the "
                 "Ousted pile - or when letting it happen would cost you your last exec. BLOCK when you hold the "
                 "exec that blocks it, or as a bluff when you are the target and would lose an exec otherwise. "
                 "Decide quickly: do not list options or explain.")
AI_EXCHANGE_GOAL = ("You just drew 2 execs from the Boardroom. Select EXACTLY 2 exec cards from your hand to return - "
                    "any 2 of your execs are allowed, and the move only ends when 2 are selected, so never pick "
                    "just 1. Return the 2 you need least and keep the rest: a CFO when you are short of coins, a "
                    "Fixer when you have 3+ coins, Counsel when someone has been hitting you; return a duplicate "
                    "first. Decide quickly: do not list options or explain.")
LAYOUT_PERCENT = 50
GOLD = "#c9a227"
TURN_RED = "red"            # the player on turn, and the move they clicked
OUT_BLUE = "blue"           # an ousted player's camera border (Jack in the Box's out colour)
NONE = "NONE"
DECK_NAME = CARDS["name"]

# ── the board ───────────────────────────────────────────────────────────────
MOVE_DECKS = ["b_income", "b_aid", "b_tax", "b_hit", "b_audit", "b_reshuffle", "b_takeover"]
OUSTED, COURT, MOVE_POOL = "ousted", "court", "move_pool"
BOARD = MOVE_DECKS + [OUSTED]
assert len(BOARD) == 8
ACTION_BY_DECK = {"b_income": "income", "b_aid": "aid", "b_tax": "cfo", "b_hit": "fixer", "b_audit": "auditor",
                  "b_reshuffle": "headhunter", "b_takeover": "takeover"}
# the response cards (one of each in every hand); field `response` on each card
ALLOW, CHALLENGE = "r_allow", "r_challenge"
RESPONSES = [c["name"] for c in CARDS["cards"] if c.get("response")]
RESPONSE_OF = {c["name"]: c["response"] for c in CARDS["cards"] if c.get("response")}
assert RESPONSES == [ALLOW, CHALLENGE, "r_block_cfo", "r_block_counsel", "r_block_auditor", "r_block_headhunter"]
EXEC_NAMES = list(CARDS["sets"]["all"])
EXEC_TYPES = ["cfo", "fixer", "auditor", "headhunter", "counsel"]
assert len(EXEC_NAMES) == 15
BLOCK_ROLE_BY_RESPONSE = {"response_block_cfo": "cfo", "response_block_counsel": "counsel",
                          "response_block_auditor": "auditor", "response_block_headhunter": "headhunter"}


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


def group(name, actions, skip=None, repeat=None, parallel=None, check_win=False):
    g = {"name": name}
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
    return S("logicalAND", *[X(f"arg{i + 1}", p) if "selector" in p else p for i, p in enumerate(params)])


def OR(*params):
    return S("logicalOR", *[X(f"arg{i + 1}", p) if "selector" in p else p for i, p in enumerate(params)])


def eq(a, b):
    return S("equals", a, b)


def neq(a, b):
    return S("notEqual", a, b)


def gt(a, b):
    return S("greaterThan", a, b)


def gte(a, b):
    return S("greaterThanOrEqual", a, b)


def if_else(cond, then, else_):
    return S("ifElse", cond, then, else_)


def name_of(player_param):
    return S("getPlayerNameById", player_param)


def obj_get(obj, key_param, default):
    return S("getCachedObjectValue", P("objectName", obj), key_param, default)


def one_list(param):
    return S("createList", param)


def score_entry(keys, values):
    return S("createList", X("arg1", S("createDict", P("keys", keys), X("values", S("createList", *values)))))


def fmt(format_key, *args):
    """formatString with a strings key as the template."""
    params = [C("format", format_key)]
    for i, a in enumerate(args):
        params.append(X(f"arg{i + 1}", a) if "selector" in a else a)
    return S("formatString", *params)


def text_of(param):
    """Anything -> text (a bot with no default submits -1; equals() on mixed types crashes)."""
    return S("formatString", P("format", "($1)"), param)


def videobox_of(player_param):
    return S("formatString", P("format", "videobox_($1)"), player_param)


def connected_duration(actor_var, secs):
    return S("ifElse",
             X("condition", S("contains", X("list", S("allConnectedUsers")), C("element", actor_var))),
             P("thenValue", secs), P("elseValue", 1))


def role_name(role_var):
    return obj_get("roleNames", C("value", role_var), C("defaultValue", role_var))


def hand_roles(player_var):
    return S("getObjectFieldList", X("list", S("playerHand", C("playerId", player_var))), P("field", "role"))


def exec_count(player_param):
    """Execs in a hand (the response cards don't count)."""
    return S("listLength", X("list", S("intersect",
                                       X("list1", S("getObjectFieldList", X("list", S("playerHand", player_param)),
                                                    P("field", "name"))),
                                       C("list2", "execNames"))))


def first_or_none(list_param):
    return S("selectElement", X("list", S("append", list_param, P("element", NONE))), P("index", 0))


def is_empty(list_var):
    return eq(X("arg1", S("listLength", C("list", list_var))), P("arg2", 0))


# ── effects: a new sound + a Noto Lottie per event (scripts/ousted/gen_ousted_media.py) ──────────────────────
MEDIA = "https://res.cloudinary.com/liars-club/"
FX = ["income", "aid", "tax", "hit", "audit", "reshuffle", "takeover", "challenge", "block", "proved", "busted",
      "lost", "ousted"]
FX_BY_ACTION = {"income": "income", "aid": "aid", "cfo": "tax", "fixer": "hit", "auditor": "audit",
                "headhunter": "reshuffle", "takeover": "takeover"}
SOUND_LENGTHS = json.load(open(os.path.join(REPO, "scripts", "sound_lengths.json")))


def fx_sound(alias):
    return MEDIA + "video/upload/audio/ousted/%s.mp3" % alias


def fx_delay(alias):
    """animateBox hold = the paired sound's length, rounded, 1-2 s (a turn game: keep it quick)."""
    return max(1, min(3 if alias in ("lost", "ousted") else 2, round(SOUND_LENGTHS.get(fx_sound(alias), 1))))


def effect(alias, who_var, skip=None):
    """The event's sound to everyone, then its animation over the cameras in cached list `who_var`
    (sound first on its own action, delay inline: feedback-animatebox-inline-delay)."""
    return [
        act("emptyAction", preset={"sounds.list": ["soundboard." + alias], "sounds.waitForSoundEnd": False},
            cached_={"playList.0": "players"}, skip=skip),
        act("animateBox", preset={"animation": alias, "delay": fx_delay(alias)}, cached_={"userIds": who_var},
            skip=skip),
    ]


def effect_of(alias_var, who_var, skip=None):
    """The same, with the alias in a cache var (the move just clicked)."""
    return [
        act("emptyAction", preset={"sounds.waitForSoundEnd": False}, cached_={"playList.0": "players"},
            computed={"sounds.list": one_list(X("arg1", S("formatString", P("format", "soundboard.($1)"),
                                                          C("arg1", alias_var))))},
            skip=skip),
        act("animateBox", preset={"delay": 2}, cached_={"animation": alias_var, "userIds": who_var}, skip=skip),
    ]


# ── strings ─────────────────────────────────────────────────────────────────
ICON = "https://res.cloudinary.com/liars-club/image/upload/icons/"
LIKE = ICON + "like.svg"
DISLIKE = ICON + "dislike.svg"


def opt(icon, widget_color):
    return {"icon": icon, "backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3",
            "textColor": "black", "widgetIconColor": widget_color}


STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",
    "welcomeHeader": "Welcome to Ousted!",
    "welcomeText": "<b>($1)</b> - in a moment, choose which players would like Ludio to teach them how to play this game!",
    "tutorialTitle": "Tutorial mode",
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {"Everybody!": opt(LIKE, "green"), "Nobody!": opt(DISLIKE, "red")},
    "whoNeedsTutorial": "($1), who needs the tutorial? Click on the players or select from the middle.",
    # tutorial
    "tut1Header": "Welcome to the boardroom",
    "tut1Text": "You hold <b>2 secret exec cards</b> and <b>2 coins</b>. Lose both execs and you are <b>ousted</b>. The <b>last exec standing</b> runs the company.",
    "tut2Header": "Your turn",
    "tut2Text": "Click a move on the board.<br/><b>Income</b> +1 coin. <b>Aid</b> +2 coins. <b>Takeover</b>: pay 7, a rival loses an exec - nothing stops it, and at 10+ coins you must.<br/>The other four claim an exec: <b>Tax</b> (CFO) +3 coins, <b>Hit</b> (Fixer) pay 3 and a rival loses an exec, <b>Audit</b> (Auditor) take 2 coins from a rival, <b>Reshuffle</b> (Headhunter) swap cards with the Boardroom.",
    "tut3Header": "Responding",
    "tut3Text": "You can claim ANY exec, whether you hold it or not. Everyone else then plays one <b>response card</b> from their hand into their video box: <b>Allow</b>, <b>Challenge</b> or a <b>Block</b>. Only the cards you may play light up, and blocks can be bluffed too. If several people challenge, the first one counts.<br/>Caught bluffing? You lose an exec. Telling the truth? You show the card, the challenger loses an exec, and you draw a fresh one.",
    "tut4Header": "Blocks",
    "tut4Text": "<b>CFO</b> blocks Aid - anyone can. <b>Counsel</b> blocks a hit; <b>Auditor</b> or <b>Headhunter</b> block an audit - only the target can block those. A block is a claim too, so anyone can challenge it.",
    "tut5Header": "Losing an exec",
    "tut5Text": "When you lose an exec, click the card you give up. It lands face-up on the <b>Ousted</b> pile, which anyone can inspect. Every camera shows its player's status: <b>2 execs</b>, <b>1 exec left</b> or <b>Ousted</b>. Lose both and you are out - your coins go back to the vault, but you stay in the call.",
    "tut6Header": "Winning",
    "tut6Text": "The last player with an exec wins the round. Your <b>coins</b> are the big number on your camera; rounds won are the small second score.",
    # round start
    "gameHeader": "Round ($1)",
    "gameText": "<b>($1)</b> goes first.",
    # move choice
    "chooseMoveQuestion": "($1), click your move. You have ($2) coins.",
    "chooseTargetQuestion": "($1), who is your target?",
    "ousted": "Ousted",
    "moveNames": {"income": "Income", "aid": "Aid", "cfo": "Tax", "fixer": "Hit", "auditor": "Audit",
                  "headhunter": "Reshuffle", "takeover": "Takeover"},
    "costByAction": {"takeover": 7, "fixer": 3},
    "gainByAction": {"income": 1, "aid": 2, "cfo": 3},
    "roleNames": {"cfo": "CFO", "fixer": "Fixer", "auditor": "Auditor", "headhunter": "Headhunter",
                  "counsel": "Counsel"},
    "announceByAction": {
        "income": "($1) takes Income: +1 coin.",
        "aid": "($1) asks for Aid: +2 coins.",
        "takeover": "($1) pays 7 coins for a Takeover on ($2)!",
        "cfo": "($1) claims the CFO to Tax: +3 coins.",
        "fixer": "($1) pays 3 and claims the Fixer: a hit on ($2)!",
        "auditor": "($1) claims the Auditor to audit ($2) for 2 coins.",
        "headhunter": "($1) claims the Headhunter to reshuffle.",
    },
    # responses (playCards prompts)
    "reactPromptFmt": "($1) Play a response card: Allow, Challenge or Block.($2)",
    "reactPromptAid": "($1) Play a response card: Allow, or Block as the CFO.",
    "reactPromptNoBlock": "($1) Play a response card: Allow or Challenge.",
    "onlyTargetBlocks": " Only ($1) can block.",
    "blockChancePrompt": "The claim stands. ($1), Block it or Allow it.",
    "blockReactPrompt": "($1) blocks as the ($2). Allow the block, or Challenge it?",
    # challenge
    "challengeHeader": "($1) challenges ($2)!",
    "challengeProvedText": "<b>($2)</b> really holds the <b>($3)</b>! ($1) loses an exec, and ($2) draws a fresh card.",
    "challengeBluffText": "<b>($2)</b> was bluffing - no ($3)! ($2) loses an exec.",
    "blockProvedText": "<b>($2)</b> really holds the <b>($3)</b>! ($1) loses an exec and the block stands.",
    "blockBluffText": "<b>($2)</b> was bluffing - no ($3)! ($2) loses an exec and the move goes ahead.",
    # block
    "blockHeader": "($1) blocks as the ($2)",
    "blockStandsHeader": "The block stands: ($1)'s move fails",
    # losing execs
    "losePrompt": "($1), you lose an exec. Click the exec you give up.",
    "lostHeader": "($1) gives up the ($2)",
    "outHeader": "($1) is ousted! Their coins go back to the vault.",
    # resolution
    "coinsHeader": "($1) collects ($2) coin(s)",
    "auditHeader": "($1) takes ($3) coin(s) from ($2)",
    "hitHeader": "The hit lands: ($2) must give up an exec",
    "takeoverHeader": "Takeover! ($2) must give up an exec",
    "exchangePrompt": "($1), keep the execs you want and return 2 execs to the Boardroom.",
    "exchangeHeader": "($1) swapped cards with the Boardroom",
    # round end
    "gameOverHeader": "($1) runs the company!",
    "gameOverText": "<b>($1)</b> is the last exec standing and wins round ($2).",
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
    "clipTitle": "Ousted",
    "secondScoreFormat": "($1) won",
    # lookups (read with getCachedObjectValue)
    "actionByDeck": ACTION_BY_DECK,
    "fxByAction": FX_BY_ACTION,
    "claimByAction": {"cfo": "cfo", "fixer": "fixer", "auditor": "auditor", "headhunter": "headhunter"},
    "blockRoleByResponse": BLOCK_ROLE_BY_RESPONSE,
    # the response cards each player may play: everyone but the target / the target
    "respOthersByAction": {
        "aid": [ALLOW, "r_block_cfo"],
        "cfo": [ALLOW, CHALLENGE],
        "fixer": [ALLOW, CHALLENGE],
        "auditor": [ALLOW, CHALLENGE],
        "headhunter": [ALLOW, CHALLENGE],
    },
    "respTargetByAction": {
        "fixer": [ALLOW, CHALLENGE, "r_block_counsel"],
        "auditor": [ALLOW, CHALLENGE, "r_block_auditor", "r_block_headhunter"],
    },
    # after a failed challenge the target may still block
    "respBlockChanceByAction": {
        "fixer": [ALLOW, "r_block_counsel"],
        "auditor": [ALLOW, "r_block_auditor", "r_block_headhunter"],
    },
}

# ── gameInitOptions ─────────────────────────────────────────────────────────
images = {
    "banner": {"url": IMG["banner"]},
    "wallpaper": {"url": IMG["wallpaper"]},
    "cardback": {"url": IMG["cardback"]},
    "cheatsheet": {"url": IMG["cheatsheet"]},
    "ousted_empty": {"url": IMG["ousted_empty"]},
    "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
    "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
}
for _k in ("cfo", "fixer", "auditor", "headhunter", "counsel", "b_takeover", "r_allow", "r_challenge",
           "r_block_cfo"):
    images[_k] = {"url": IMG[_k]}

game_init = {
    "aiBotModel": AI_MODEL,
    "aiBotVisionModel": AI_VISION_MODEL,
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": False,
    "allowPlayerBecomeSpectator": False,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 3,
    "maxPlayers": 6,
    "preferredPlayersQnt": [4, 5, 6],
    "showImageRowOnSmallScreen": False,
    "minExtraRoles": 0,
    "maxExtraRoles": 0,
    "time": 15,
    "notChangeLayoutAfterGame": True,
    "teams": {
        "all": {"id": "all", "name": "All", "description": "Rival executives fighting for the company.",
                "color": GOLD, "roles": ["player"]},
        # each player's status on their camera: a fake ROLE per status, each on its own coloured team, shown
        # with showFakeRole (Ankit 2026-10-10; the fake-team version only coloured the name)
        "twoExecs": {"id": "twoExecs", "name": "2 execs", "description": "Both execs still in play.",
                     "color": "#2E8B57", "roles": ["status_two"]},
        "oneExec": {"id": "oneExec", "name": "1 exec left", "description": "One exec lost - one more and they are out.",
                    "color": "#E07A10", "roles": ["status_one"]},
        "outExecs": {"id": "outExecs", "name": "Ousted", "description": "Both execs lost - out of the company.",
                     "color": "#5A5A5A", "roles": ["status_out"]}
    },
    "roles": [
        {
            "roleInfo": {
                "id": "player", "name": "Executive",
                "description": "Bluff, block and challenge your way to being the last exec standing.",
                "avatar": "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp",
                "team": "all", "prefix": "an ",
            },
            "isDefaultRole": True,
            "isRequired": True,
        },
    ] + [
        {"roleInfo": {"id": rid, "name": rname, "description": rdesc, "team": team}, "isRequired": False}
        for rid, rname, rdesc, team in (
            ("status_two", "2 execs", "Both execs still in play.", "twoExecs"),
            ("status_one", "1 exec left", "One exec lost - one more and they are out.", "oneExec"),
            ("status_out", "Ousted", "Both execs lost - out of the company.", "outExecs"),
        )
    ],
    "rolesPreset": {},
    "cheatsheet": {"label": "Cheatsheet", "image": IMG["cheatsheet"]},
    "images": images,
    "strings": {"Default": STRINGS},
    "animations": dict(
        {"winner": "https://res.cloudinary.com/liars-club/raw/upload/animations/hostile_takeover/winner.json"},
        **{a: MEDIA + "raw/upload/animations/ousted/%s.json" % a for a in FX}),
    "soundboard": {
        "default": dict(
            {"reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
             "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3"},
            **{a: fx_sound(a) for a in FX}),
    },
}

visual_settings = {
    "backgroundColor": "#101820",
    "textColor": "#f5f1e6",
    "borderColor": GOLD,
    "increaseHandHeight": True,
    "isCardAnimationsOff": True,
    "cardHandBackgroundImage": IMG["board"],
}

# ── beforeLoopActions ───────────────────────────────────────────────────────
HOST_SVC = var("host", S(
    "ifElse",
    X("condition", S("contains", X("list", S("allPlayers")), X("element", S("getHostPlayerId")))),
    X("thenValue", one_list(X("arg1", S("getHostPlayerId")))),
    X("elseValue", one_list(C("arg1", "players.0"))),
))

init_svc = [
    var("players", S("allPlayers")),
    var("numPlayers", S("listLength", C("list", "players"))),
    var("alive", S("allPlayers")),
    var("gameNum", 1),
    var("turnIdx", 0),
    var("playAgain", True),
    var("reset", False),
    # the board and the cards (mechanical lists, not display copy)
    var("boardDecks", BOARD),
    var("moveDecks", MOVE_DECKS),
    var("blankLabels", [""] * len(MOVE_DECKS)),
    var("movesAll", MOVE_DECKS),
    var("movesNoTakeover", MOVE_DECKS[:-1]),
    var("movesPoor", ["b_income", "b_aid", "b_tax", "b_audit", "b_reshuffle"]),
    var("movesForced", ["b_takeover"]),
    var("execNames", EXEC_NAMES),
    var("execTypes", EXEC_TYPES),
    var("moveTypes", ["move_" + d[2:] for d in MOVE_DECKS]),
    var("outPlayers", []),
    var("responseTypes", ["response_" + RESPONSE_OF[r] for r in RESPONSES]),
    var("respCounter", [ALLOW, CHALLENGE]),
    var("respAllowOnly", [ALLOW]),
    var("targetedActions", ["takeover", "fixer", "auditor"]),
    var("targetBlockActions", ["fixer", "auditor"]),
    var("noReactionActions", ["income", "takeover"]),
    var("coinActions", ["income", "aid", "cfo"]),
    var("attackActions", ["fixer", "takeover"]),
    # per-turn state, initialised so every contains() has a list to read
    var("actor", NONE),
    var("actorList", []),
    var("othersAlive", []),
    var("target", NONE),
    var("targetList", []),
    var("action", "income"),
    var("claimRole", "none"),
    var("challenger", NONE),
    var("blocker", NONE),
    var("blockRole", "none"),
    var("blockChallenger", NONE),
    var("pendingLoser", NONE),
    var("loserList", []),
    var("responders", []),
    var("numResponders", 0),
    var("responseOrder", []),
    var("scanList", []),
    var("scanLen", 0),
    var("wSingles", {}),
    var("wDecks", {}),
    var("wPlayables", {}),
    var("wDurations", {}),
    var("respOthers", []),
    var("respTarget", []),
    var("legalMoves", []),
    var("actorRoles", []),
    var("blockerRoles", []),
    var("actionAlive", True),
    var("targetDead", False),
]

welcome = act(
    "createNotification",
    preset={"duration": 8},
    cached_={"to": "players", "header": "welcomeHeader", "image": "bannerImg"},
    computed={"text": fmt("welcomeText",
                          S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "host")))))},
)

# Tutorial createMixVote - shark.json's validator-approved hoisted form of the
# enigma/emeralds reference; the "Everybody!" comparison literal stays (parity).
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
            "question": fmt("whoNeedsTutorial", S("getPlayerNameById", C("id", "host.0"))),
        },
    },
    "saveValueInCache": [
        var("voteResult", cached("lastActionResult.voteResult")),
        var("learners", S(
            "ifElse",
            X("condition", S("contains", C("list", "players"), C("element", "voteResult.0"))),
            C("thenValue", "voteResult"),
            X("elseValue", S(
                "ifElse",
                X("condition", S("contains", C("list", "voteResult"), P("element", "Everybody!"))),
                C("thenValue", "players"),
                P("elseValue", []),
            )),
        )),
        var("tutorial", gt(X("arg1", S("listLength", C("list", "learners"))), P("arg2", 0))),
    ],
}

SHOW_SCORE = act("showScore", preset={"order": "highest"}, cached_={"from": "players", "to": "players"})
SHOW_SECOND = act("showScore", preset={"secondScore": True, "order": "highest"},
                  cached_={"from": "players", "to": "players", "format": "secondScoreFormat"})


def board_deck(name):
    """A clickable board deck holding its one move card (its own set in the deck JSON)."""
    return act("createDeck", preset={"name": DECK_NAME, "set": name, "customName": name, "public": True,
                                     "counter": False, "enlargeOnHover": True})


before_loop = [
    act("changeBackground", cached_={"image": "wallpaperImg"}),
    act("emptyAction", svc=init_svc),
    act("emptyAction", svc=[HOST_SVC]),
    welcome,
    tutorial_vote,
    act("createDeck", preset={"name": DECK_NAME, "set": "all", "customName": "supply"}),
] + [
    # one hidden pile per response card (6 identical copies), so a plain dealDeck gives every player one
    act("createDeck", preset={"name": DECK_NAME, "set": "pool_" + r, "customName": "pool_" + r}) for r in RESPONSES
] + [
    # a second copy of each move card: the one shown in the mover's video box during their turn
    act("createDeck", preset={"name": DECK_NAME, "set": "move_pool", "customName": MOVE_POOL}),
    act("createCustomDeck", preset={"name": COURT, "public": True, "facedown": True, "counter": True,
                                    "cardback": "cardback"}),
    act("moveCards", preset={"type": "deck", "from": "supply", "to": COURT, "facedown": True}),
] + [board_deck(d) for d in MOVE_DECKS] + [
    # lost execs, face up, one inspectable pile for the whole table
    act("createCustomDeck", preset={"name": OUSTED, "public": True, "counter": True, "inspectDeck": True,
                                    "enlargeOnHover": True, "emptyImage": IMG["ousted_empty"]},
        cached_={"label": "ousted"}),
    # each player's response card for the current window, face up under their camera
    act("createVideoboxDecks", preset={"cardback": "cardback"}, cached_={"players": "players"}),
    act("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": LAYOUT_PERCENT}),
    act("setImagesRow", preset={"maxHeight": 230, "images": ["transparent"]}),
    act("showHand", preset={"to": "spectators"}, cached_={"from": "players"}),
    SHOW_SCORE,
    SHOW_SECOND,
]

# ── gameLoop: tutorial + board ──────────────────────────────────────────────
SKIP_NO_TUTORIAL = [NOT(C("arg", "tutorial"))]
SKIP_AFTER_FIRST_LOOP = [gt(C("arg1", "gameLoopIndex"), P("arg2", 0))]
SKIP_ON_FIRST_LOOP = [eq(C("arg1", "gameLoopIndex"), P("arg2", 0))]
REPEAT_PLAYERS = {"qnt": cached("numPlayers")}


def tut(header, text, image=None, images=None, duration=22):
    preset = {"duration": duration}
    if image:
        preset["image"] = image
    if images:
        preset["images"] = images
    return act("createNotification", preset=preset, cached_={"to": "learners", "header": header, "text": text})


tutorial_group = group("Tutorial", [
    act("createNotification", preset={"duration": 14},
        cached_={"to": "learners", "header": "tut1Header", "text": "tut1Text", "image": "bannerImg"}),
    tut("tut2Header", "tut2Text", image="cheatsheet", duration=30),
    tut("tut3Header", "tut3Text", images=["r_allow", "r_challenge", "r_block_cfo"], duration=28),
    tut("tut4Header", "tut4Text", images=["cfo", "counsel", "auditor", "headhunter"], duration=22),
    tut("tut5Header", "tut5Text", image="ousted_empty", duration=18),
    tut("tut6Header", "tut6Text", image="winner", duration=14),
    act("emptyAction", svc=[var("tutorial", False)]),
], skip=SKIP_NO_TUTORIAL)

# the response cards are dealt once and stay in the hands (they go back after every window)
setup_board = group("Setup board", [
    act("createGenericCardWidget",
        preset={"ratio": "0.77", "dimensions": [2, 4], "cardback": "cardback", "textColor": "black",
                "backgroundImage": IMG["board"]},
        cached_={"decks": "boardDecks"}),
] + [
    act("dealDeck", preset={"deck": "pool_" + r, "qnt": 1, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"})
    for r in RESPONSES
] + [
    act("startClip", cached_={"title": "clipTitle"}),
], skip=SKIP_AFTER_FIRST_LOOP)

CLEAR_BOARD = [
    act("removeAllHighlightDecks"),
    act("setDeckLabels", cached_={"decks": "moveDecks", "labels": "blankLabels"}),
]

# ── gameLoop: new round (also the rematch reset) ────────────────────────────
rematch_reset = group("Rematch: revive and recall", [
    act("restoreWidget", preset={"id": "GenericCardWidget"}),
    # execs only: the response cards stay in the hands
    act("recallCards", preset={"deck": COURT}, cached_={"targets": "players", "type": "execTypes"}),
    act("moveCards", preset={"type": "deck", "from": OUSTED, "to": COURT, "facedown": True}),
], skip=SKIP_ON_FIRST_LOOP)

new_game = group("New round", CLEAR_BOARD + [
    act("shuffleDeck", preset={"deck": COURT}),
    act("dealDeck", preset={"deck": COURT, "qnt": 2, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "players"}),
    act("showAllPlayersHands"),
    act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "players"), P("arg2", 2)])}),
    act("removeAllHighlights"),
    act("hideRole", cached_={"from": "players", "to": "players"}),
    act("showFakeRole", preset={"roleId": "status_two"}, cached_={"from": "players", "to": "players"}),
    act("emptyAction", svc=[
        var("alive", cached("players")),
        var("outPlayers", []),
        var("turnIdx", S("remainder", X("arg1", S("dec", C("arg", "gameNum"))), C("arg2", "numPlayers"))),
        var("starter", S("selectElement", C("list", "players"), C("index", "turnIdx"))),
    ]),
    act("createNotification", preset={"duration": 5}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameHeader", C("arg1", "gameNum")),
            "text": fmt("gameText", name_of(C("id", "starter"))),
        }),
])

# ── turn loop ───────────────────────────────────────────────────────────────
legal_moves = if_else(
    X("condition", gte(C("arg1", "coins"), P("arg2", 10))),
    C("thenValue", "movesForced"),
    X("elseValue", if_else(
        X("condition", gte(C("arg1", "coins"), P("arg2", 7))),
        C("thenValue", "movesAll"),
        X("elseValue", if_else(
            X("condition", gte(C("arg1", "coins"), P("arg2", 3))),
            C("thenValue", "movesNoTakeover"),
            C("elseValue", "movesPoor"),
        )),
    )),
)

turn_setup = group("Turn setup", [
    act("emptyAction", svc=[
        var("actor", S("selectElement", C("list", "players"), C("index", "turnIdx"))),
        var("actorName", name_of(C("id", "actor"))),
        var("actorList", one_list(C("arg1", "actor"))),
        var("actorAlive", S("contains", C("list", "alive"), C("element", "actor"))),
        var("skipTurn", NOT(C("arg", "actorAlive"))),
        var("coins", S("getPlayerScore", C("playerId", "actor"))),
        var("othersAlive", S("listsSubtract", C("list1", "alive"), C("list2", "actorList"))),
        var("legalMoves", legal_moves),
        # a bot's move is its default click: a random legal move; a human who times out takes the
        # first legal one (Income, or the forced Takeover)
        var("actorIsBot", S("contains", X("list", S("allRobotPlayers")), C("element", "actor"))),
        var("defaultMove", if_else(C("condition", "actorIsBot"),
                                   X("thenValue", S("randomElement", C("list", "legalMoves"))),
                                   C("elseValue", "legalMoves.0"))),
        var("target", NONE),
        var("targetName", ""),
        var("targetList", []),
        var("action", "income"),
        var("claimRole", "none"),
        var("isCharacter", False),
        var("needsTarget", False),
        var("cost", 0),
        var("noCost", True),
        var("noReaction", True),
        var("challenger", NONE),
        var("blocker", NONE),
        var("blockRole", "none"),
        var("blockChallenger", NONE),
        var("pendingLoser", NONE),
        var("claimProved", False),
        var("isAid", False),
        var("targetCanBlock", False),
        var("windowSkip", True),
        # a dead player's turn is skipped end to end: nothing may resolve
        var("actionAlive", cached("actorAlive")),
        var("targetDead", False),
        var("blocked", False),
        var("challenged", False),
        var("blockChallenged", False),
    ]),
])

SKIP_TURN = cached("skipTurn")
OUT_BORDERS = act("highlightPlayers", preset={"color": OUT_BLUE}, cached_={"listOfPlayers": "outPlayers"},
                  skip=is_empty("outPlayers"))


def click_svc(actors_var, default_deck_var, who_var, deck_var):
    """Read a first-click selectCentralWidgetDeck: who clicked (an eligible actor, else NONE) and which
    deck, as text. A timeout with no click leaves lastActionResult as the previous action's result
    (a bare player id after a createCardVote), so that is read as {} (Jack in the Box guard)."""
    return [
        var("staleResult", S("contains", X("list", S("allPlayers")),
                             X("element", text_of(C("arg1", "lastActionResult"))))),
        var("clickResult", if_else(C("condition", "staleResult"), P("thenValue", {}), C("elseValue", "lastActionResult"))),
        var("clickers", S("intersect", X("list1", S("getObjectKeys", C("obj", "clickResult"))), C("list2", actors_var))),
        var(who_var, first_or_none(C("list", "clickers"))),
        var(deck_var, text_of(X("arg1", obj_get("clickResult", C("value", who_var), C("defaultValue", default_deck_var))))),
    ]


choose_move = group("Choose a move", [
    act("highlightPlayers", preset={"color": TURN_RED}, cached_={"listOfPlayers": "actorList"}),
    act("selectCentralWidgetDeck",
        preset={"terminationCondition": "get_needed_votes", "neededVotes": 1, "pulse": False, "privatePrompt": False,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "actorList", "decks": "legalMoves", "defaultSelect": "defaultMove",
                 "playList.0": "actorList"},
        computed={
            "question": fmt("chooseMoveQuestion", C("arg1", "actorName"), C("arg2", "coins")),
            "duration": connected_duration("actor", ACTION_SECONDS),
        },
        svc=click_svc("actorList", "defaultMove", "mover", "clickedMove")),
    act("emptyAction", svc=[
        var("moveDeck", if_else(X("condition", S("contains", C("list", "legalMoves"), C("element", "clickedMove"))),
                                C("thenValue", "clickedMove"), C("elseValue", "defaultMove"))),
        var("moveDeckList", one_list(C("arg1", "moveDeck"))),
        var("action", obj_get("actionByDeck", C("value", "moveDeck"), P("defaultValue", "income"))),
        var("moveName", obj_get("moveNames", C("value", "action"), C("defaultValue", "action"))),
        var("claimRole", obj_get("claimByAction", C("value", "action"), P("defaultValue", "none"))),
        var("isCharacter", neq(C("arg1", "claimRole"), P("arg2", "none"))),
        var("needsTarget", S("contains", C("list", "targetedActions"), C("element", "action"))),
        var("cost", obj_get("costByAction", C("value", "action"), P("defaultValue", 0))),
        var("noCost", eq(C("arg1", "cost"), P("arg2", 0))),
        var("noReaction", S("contains", C("list", "noReactionActions"), C("element", "action"))),
        var("isAid", eq(C("arg1", "action"), P("arg2", "aid"))),
        var("moveFx", obj_get("fxByAction", C("value", "action"), P("defaultValue", "income"))),
    ]),
    # the move is shown on the board: its deck outlined red and labelled with the mover, plus the move's
    # own sound and animation on the mover's camera
    act("highlightDecks", preset={"color": TURN_RED}, cached_={"decks": "moveDeckList"}),
    act("setDeckLabel", cached_={"deck": "moveDeck", "label": "actorName"}),
    act("moveCards", preset={"type": "deck", "from": MOVE_POOL},
        cached_={"cardNames": "moveDeckList"}, computed={"to": videobox_of(C("arg1", "actor"))}),
    *effect_of("moveFx", "actorList"),
], skip=[SKIP_TURN])

choose_target = group("Choose target", [
    act("createCardVote",
        preset={"terminationCondition": "get_all_votes", "answersQuantity": 1, "allowFewerAnswers": False,
                "allowSkipping": False, "allowRevoting": True, "oneClick": True,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
        cached_={"actors": "actorList", "targets": "othersAlive", "playList.1": "actorList"},
        computed={
            "question": fmt("chooseTargetQuestion", C("arg1", "actorName")),
            "duration": connected_duration("actor", TARGET_SECONDS),
        },
        post="randomSelectForOneAnswerTargetVote",
        svc=[
            var("target", S("selectElement",
                            X("list", S("append", C("list", "lastActionResult"),
                                        X("element", S("randomElement", C("list", "othersAlive"))))),
                            P("index", 0))),
            var("targetName", name_of(C("id", "target"))),
            var("targetList", one_list(C("arg1", "target"))),
        ]),
], skip=[SKIP_TURN, NOT(C("arg", "needsTarget"))])

announce = group("Announce and pay", [
    act("updateScore", computed={"scores": score_entry(
        ["list", "delta"], [C("arg1", "actorList"), X("arg2", S("negate", C("arg", "cost")))])},
        skip=cached("noCost")),
    act("emptyAction", svc=[
        var("announceText", S("formatString",
                              X("format", obj_get("announceByAction", C("value", "action"), C("defaultValue", "action"))),
                              C("arg1", "actorName"), C("arg2", "targetName"))),
        var("targetCanBlock", S("contains", C("list", "targetBlockActions"), C("element", "action"))),
        # no response window for Income / Takeover (the window's own setup re-checks who can respond)
        var("windowSkip", cached("noReaction")),
        var("reactPrompt", if_else(
            C("condition", "isAid"),
            X("thenValue", fmt("reactPromptAid", C("arg1", "announceText"))),
            X("elseValue", if_else(C("condition", "targetCanBlock"),
                                   X("thenValue", fmt("reactPromptFmt", C("arg1", "announceText"),
                                                      X("arg2", fmt("onlyTargetBlocks", C("arg1", "targetName"))))),
                                   X("elseValue", fmt("reactPromptNoBlock", C("arg1", "announceText"))))))),
    ]),
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True},
        cached_={"to": "players", "header": "moveName", "text": "announceText"},
        computed={"image": S("ifElse", C("condition", "isCharacter"), C("thenValue", "claimRole"),
                             C("elseValue", "bannerImg"))}),
], skip=[SKIP_TURN])

# ── response windows ────────────────────────────────────────────────────────
# Every responder - human or bot - plays one response card from their hand into their own video box, all at once
# (a smart-parallel playCards). Bots decide with AI (aiBotContext); playableInclude limits everyone to the
# responses legal for them.
ME = S("selectElement", C("list", "responders"), C("index", "spaIndex"))


def branch(dict_var, default=None):
    """This parallel branch's entry of a per-responder dict built in the window's setup (keyed by the
    responder's index, the Airlock form), so the parallel block only reads."""
    return S("getCachedObjectValue", P("objectName", dict_var), C("value", "spaIndex"),
             default if default is not None else P("defaultValue", ""))


def put(dict_var, value_sel):
    """dict_var[repeatIndex] = value, during the window's setup repeat."""
    return S("setCachedObjectFieldValue", P("objectName", dict_var), C("fieldName", "repeatIndex"),
             X("value", value_sel))


def return_responses(name, skip, keep_vars=("actor",)):
    """Every card in a video box goes back to its owner's hand, by count. Boxes that must keep their card are
    skipped: mid-turn the mover's (their move card; they have no response card before the block challenge) and
    the blocker's during the block challenge. At turn end the move card has gone back first, so nobody is kept."""
    keep = [eq(C("arg1", "rpCount"), P("arg2", 0))]
    for kv in keep_vars:
        keep.append(eq(C("arg1", "rp"), C("arg2", kv)))
    return group(name, [
        act("emptyAction", svc=[
            var("rp", S("selectElement", C("list", "players"), C("index", "repeatIndex"))),
            var("rpDeck", videobox_of(C("arg1", "rp"))),
            var("rpCount", S("listLength", X("list", S("getDeckCards", C("deck", "rpDeck"))))),
            var("rpList", one_list(C("arg1", "rp"))),
        ]),
        act("dealDeck", preset={"sortBy": "weight", "order": "asc"},
            cached_={"deck": "rpDeck", "qnt": "rpCount", "targets": "rpList"},
            skip=keep),
    ], skip=skip, repeat=REPEAT_PLAYERS)


def window_setup(name, skip, responders, resp_others, resp_target, prompt):
    """Precompute a window, sequentially: who responds and, per responder, which response cards are playable
    (dicts keyed by branch index, so the parallel block only reads)."""
    return [
        group(name + ": setup", [
            act("emptyAction", svc=[
                var("responders", responders),
                var("numResponders", S("listLength", C("list", "responders"))),
                var("respOthers", resp_others),
                var("respTarget", resp_target),
                var("reactPrompt", prompt),
                var("responseOrder", []),
                var("wSingles", {}),
                var("wDecks", {}),
                var("wPlayables", {}),
                var("wDurations", {}),
                var("windowSkip", is_empty("responders")),
            ]),
        ], skip=skip),
        group(name + ": legal cards", [
            act("emptyAction", svc=[
                var("wp", S("selectElement", C("list", "responders"), C("index", "repeatIndex"))),
                var("wSingles", put("wSingles", one_list(C("arg1", "wp")))),
                var("wDecks", put("wDecks", videobox_of(C("arg1", "wp")))),
                var("wPlayables", put("wPlayables", if_else(X("condition", eq(C("arg1", "wp"), C("arg2", "target"))),
                                                            C("thenValue", "respTarget"),
                                                            C("elseValue", "respOthers")))),
                var("wDurations", put("wDurations", connected_duration("wp", REACT_SECONDS))),
            ]),
        ], skip=skip + [cached("windowSkip")], repeat={"qnt": cached("numResponders")}),
    ]


def response_window(name, skip):
    """Everyone in `responders` plays one response card into their own video box, at the same time. No
    stage-level skip on a parallel block: the playCards carries the window's skips (all precomputed), plus
    windowSkip, which that window's setup just wrote."""
    return group(name, [
        act("playCards",
            preset={"minCards": 1, "maxCards": 1, "oneClick": True, "playable": "availableCards",
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                    "aiBotContext.enabled": True, "aiBotContext.summary": AI_SUMMARY,
                    "aiBotContext.goal": AI_REACT_GOAL},
            cached_={"notification": "reactPrompt"},
            computed={
                "actor": ME,
                "target": branch("wDecks"),
                "playList.0": branch("wSingles"),
                "playableInclude.cards": branch("wPlayables", C("defaultValue", "respAllowOnly")),
                "duration": branch("wDurations", P("defaultValue", REACT_SECONDS)),
            },
            # no response in time = Allow
            post={"handler": "playOneCardByName", "params": [P("name", ALLOW)]},
            # play order, so the first challenger / blocker counts; one self-contained entry (no shared scratch)
            svc=[var("responseOrder", S("append", C("list", "responseOrder"), X("element", ME)))],
            skip=skip + [cached("windowSkip")]),
    ], parallel={"type": "smart", "qnt": cached("numResponders")})


def read_responses(name, skip, mode):
    """After a window: walk the players in play order (then the rest) and read the card in each video box.
    mode "claim": first Challenge -> challenger; first Block -> blocker + blockRole
    mode "block": first Block -> blocker + blockRole
    mode "counter": first Challenge -> blockChallenger"""
    svc = [
        var("sp", S("selectElement", C("list", "scanList"), C("index", "repeatIndex"))),
        var("spResp", text_of(X("arg1", first_or_none(X("list", S("intersect",
            X("list1", S("getObjectFieldList", X("list", S("getDeckCards", X("deck", videobox_of(C("arg1", "sp"))))),
                         P("field", "type"))),
            C("list2", "responseTypes"))))))),
    ]
    if mode in ("claim", "counter"):
        who, flag = ("blockChallenger", "blockChallenged") if mode == "counter" else ("challenger", "challenged")
        svc += [
            var("spNewChallenge", AND(eq(C("arg1", "spResp"), P("arg2", "response_challenge")),
                                      eq(C("arg1", who), P("arg2", NONE)))),
            var(who, if_else(C("condition", "spNewChallenge"), C("thenValue", "sp"), C("elseValue", who))),
            var(flag, neq(C("arg1", who), P("arg2", NONE))),
        ]
    if mode in ("claim", "block"):
        svc += [
            var("spBlockRole", obj_get("blockRoleByResponse", C("value", "spResp"), P("defaultValue", "none"))),
            var("spNewBlock", AND(neq(C("arg1", "spBlockRole"), P("arg2", "none")),
                                  eq(C("arg1", "blocker"), P("arg2", NONE)))),
            var("blockRole", if_else(C("condition", "spNewBlock"), C("thenValue", "spBlockRole"),
                                     C("elseValue", "blockRole"))),
            var("blocker", if_else(C("condition", "spNewBlock"), C("thenValue", "sp"), C("elseValue", "blocker"))),
            var("blocked", neq(C("arg1", "blocker"), P("arg2", NONE))),
        ]
    return [
        group(name + ": order", [
            act("emptyAction", svc=[
                var("scanList", S("concat", C("list1", "responseOrder"), C("list2", "responders"))),
                var("scanLen", S("listLength", C("list", "scanList"))),
            ]),
        ], skip=skip + [cached("windowSkip")]),
        group(name + ": read", [act("emptyAction", svc=svc)],
              skip=skip + [cached("windowSkip")], repeat={"qnt": cached("scanLen")}),
    ]


SKIP_NO_CLAIM_WINDOW = [SKIP_TURN, cached("noReaction")]
claim_window = [response_window("Responses", SKIP_NO_CLAIM_WINDOW)] + read_responses("Responses", SKIP_NO_CLAIM_WINDOW,
                                                                                   "claim")


def prove_in_videobox(owner_var, owner_list_var, role_var):
    """A proved claim: the real exec goes face up into its owner's video box for everyone to see (the outcome
    pop-up covers the pause), then back into the Boardroom; the owner draws a fresh card."""
    skip_bluff = NOT(C("arg", "claimProved"))
    show = act("recallCards", preset={"qnt": 1},
               cached_={"targets": owner_list_var},
               computed={"deck": videobox_of(C("arg1", owner_var)), "type": one_list(C("arg1", role_var))},
               skip=skip_bluff)
    back = [
        act("moveCards", preset={"type": "deck", "to": COURT, "facedown": True},
            cached_={"cardType": role_var}, computed={"from": videobox_of(C("arg1", owner_var))}, skip=skip_bluff),
        act("shuffleDeck", preset={"deck": COURT}, skip=skip_bluff),
        act("dealDeck", preset={"deck": COURT, "qnt": 1, "sortBy": "weight", "order": "asc"},
            cached_={"targets": owner_list_var}, skip=skip_bluff),
    ]
    return show, back


_show_claim, _back_claim = prove_in_videobox("actor", "actorList", "claimRole")
challenge_resolve = group("Challenge: resolve", [
    act("emptyAction", svc=[
        var("actorRoles", hand_roles("actor")),
        var("claimProved", S("contains", C("list", "actorRoles"), C("element", "claimRole"))),
        var("challengerName", name_of(C("id", "challenger"))),
        var("challengerList", one_list(C("arg1", "challenger"))),
        var("claimRoleName", role_name("claimRole")),
        var("pendingLoser", S("ifElse", C("condition", "claimProved"), C("thenValue", "challenger"),
                              C("elseValue", "actor"))),
        var("actionAlive", cached("claimProved")),
    ]),
    *effect("challenge", "challengerList"),
    _show_claim,
    *effect("proved", "actorList", skip=NOT(C("arg", "claimProved"))),
    *effect("busted", "actorList", skip=cached("claimProved")),
    act("createNotification", preset={"duration": 5},
        cached_={"to": "players", "image": "claimRole"},
        computed={
            "header": fmt("challengeHeader", C("arg1", "challengerName"), C("arg2", "actorName")),
            "text": S("formatString",
                      X("format", S("ifElse", C("condition", "claimProved"), C("thenValue", "challengeProvedText"),
                                    C("elseValue", "challengeBluffText"))),
                      C("arg1", "challengerName"), C("arg2", "actorName"), C("arg3", "claimRoleName")),
        }),
    # a successful challenge refunds the action's cost (the Fixer's 3 coins)
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "actorList"), C("arg2", "cost")])},
        skip=[cached("claimProved"), cached("noCost")]),
] + _back_claim, skip=[NOT(C("arg", "challenged"))])


def lose_exec_group(suffix):
    skip_alive = NOT(C("arg", "loserOut"))
    return group(f"Lose an exec ({suffix})", [
        act("emptyAction", svc=[
            var("loserName", name_of(C("id", "pendingLoser"))),
            var("loserList", one_list(C("arg1", "pendingLoser"))),
        ]),
        # the lost exec lands face up on the one Ousted pile (response cards can't be given up)
        act("playCards",
            preset={"minCards": 1, "maxCards": 1, "oneClick": True, "playable": "availableCards", "target": OUSTED,
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached_={"actor": "pendingLoser", "playList.0": "loserList", "playableInclude.cards": "execNames"},
            computed={
                "notification": fmt("losePrompt", C("arg1", "loserName")),
                "duration": connected_duration("pendingLoser", LOSE_SECONDS),
            },
            post="playOneRandomCard",
            svc=[var("lostRole", S("getCardField", C("cardId", "lastActionResult.cards.0"), P("field", "role")))]),
        act("emptyAction", svc=[
            var("lostRoleName", role_name("lostRole")),
            var("loserExecs", exec_count(C("playerId", "pendingLoser"))),
            var("loserOut", eq(C("arg1", "loserExecs"), P("arg2", 0))),
        ]),
        *effect("lost", "loserList", skip=cached("loserOut")),
        act("createNotification", preset={"duration": 3, "isAnnounceOnly": True},
            cached_={"to": "players", "image": "lostRole"},
            computed={"header": fmt("lostHeader", C("arg1", "loserName"), C("arg2", "lostRoleName"))}),
        *effect("ousted", "loserList", skip=skip_alive),
        # no killPlayers (Ankit 2026-10-10): the camera badge says it, and they keep talking
        act("hideRole", cached_={"from": "loserList", "to": "players"}),
        act("showFakeRole", cached_={"from": "loserList", "to": "players"},
            computed={"roleId": if_else(C("condition", "loserOut"), P("thenValue", "status_out"),
                                        P("elseValue", "status_one"))}),
        # ousted: out of `alive` and a blue camera border for the rest of the round (Jack in the Box's out colour)
        act("emptyAction", svc=[
            var("alive", S("listsSubtract", C("list1", "alive"), C("list2", "loserList"))),
            var("outPlayers", S("concat", C("list1", "outPlayers"), C("list2", "loserList"))),
        ], skip=skip_alive),
        OUT_BORDERS,
        act("updateScore", computed={"scores": score_entry(["list", "score"], [C("arg1", "loserList"), P("arg2", 0)])},
            skip=skip_alive),
        act("createNotification", preset={"duration": 3, "isAnnounceOnly": True},
            cached_={"to": "players", "image": "bannerImg"},
            computed={"header": fmt("outHeader", C("arg1", "loserName"))},
            skip=skip_alive),
        act("emptyAction", svc=[
            var("targetDead", AND(C("arg1", "needsTarget"),
                                  NOT(X("arg", S("contains", C("list", "alive"), C("element", "target")))))),
            var("actionAlive", AND(C("arg1", "actionAlive"),
                                   S("contains", C("list", "alive"), C("element", "actor")))),
            var("pendingLoser", NONE),
        ]),
    ], skip=[eq(C("arg1", "pendingLoser"), P("arg2", NONE))])


# After a failed challenge on a hit or audit, the target still gets to block (Coup rules) - unless they
# already played a Block in the first window.
SKIP_NO_BLOCK_CHANCE = [NOT(C("arg", "challenged")), NOT(C("arg", "actionAlive")), cached("blocked"),
                        cached("targetDead"), NOT(C("arg", "targetCanBlock"))]
block_chance = [
    return_responses("Block chance: cards back", SKIP_NO_BLOCK_CHANCE),
] + window_setup("Block chance", SKIP_NO_BLOCK_CHANCE,
                 responders=cached("targetList"),
                 resp_others=cached("respAllowOnly"),
                 resp_target=obj_get("respBlockChanceByAction", C("value", "action"), C("defaultValue", "respAllowOnly")),
                 prompt=fmt("blockChancePrompt", C("arg1", "targetName"))) + [response_window("Block chance", SKIP_NO_BLOCK_CHANCE)] + read_responses("Block chance", SKIP_NO_BLOCK_CHANCE, "block")

SKIP_NO_BLOCK = [NOT(C("arg", "actionAlive")), NOT(C("arg", "blocked")), cached("targetDead")]

block_declared = group("Block declared", [
    act("emptyAction", svc=[
        var("blockerName", name_of(C("id", "blocker"))),
        var("blockerList", one_list(C("arg1", "blocker"))),
        var("blockRoleName", role_name("blockRole")),
    ]),
    *effect("block", "blockerList"),
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True},
        cached_={"to": "players", "image": "blockRole"},
        computed={"header": fmt("blockHeader", C("arg1", "blockerName"), C("arg2", "blockRoleName"))}),
], skip=SKIP_NO_BLOCK)

# everyone but the blocker may challenge the block; the blocker's Block card stays in their video box
block_counter = [
    return_responses("Block challenge: cards back", SKIP_NO_BLOCK, keep_vars=("actor", "blocker")),
] + window_setup("Block challenge", SKIP_NO_BLOCK,
                 responders=S("listsSubtract", C("list1", "alive"), C("list2", "blockerList")),
                 resp_others=cached("respCounter"),
                 resp_target=cached("respCounter"),
                 prompt=fmt("blockReactPrompt", C("arg1", "blockerName"), C("arg2", "blockRoleName"))) + [
    response_window("Block challenge", SKIP_NO_BLOCK)] + read_responses("Block challenge", SKIP_NO_BLOCK, "counter")

_show_block, _back_block = prove_in_videobox("blocker", "blockerList", "blockRole")
block_resolve = group("Block challenge: resolve", [
    act("emptyAction", svc=[
        var("blockerRoles", hand_roles("blocker")),
        var("claimProved", S("contains", C("list", "blockerRoles"), C("element", "blockRole"))),
        var("blockChallengerName", name_of(C("id", "blockChallenger"))),
        var("blockChallengerList", one_list(C("arg1", "blockChallenger"))),
        var("pendingLoser", S("ifElse", C("condition", "claimProved"), C("thenValue", "blockChallenger"),
                              C("elseValue", "blocker"))),
        var("actionAlive", NOT(C("arg", "claimProved"))),
    ]),
    *effect("challenge", "blockChallengerList"),
    _show_block,
    *effect("proved", "blockerList", skip=NOT(C("arg", "claimProved"))),
    *effect("busted", "blockerList", skip=cached("claimProved")),
    act("createNotification", preset={"duration": 5},
        cached_={"to": "players", "image": "blockRole"},
        computed={
            "header": fmt("challengeHeader", C("arg1", "blockChallengerName"), C("arg2", "blockerName")),
            "text": S("formatString",
                      X("format", S("ifElse", C("condition", "claimProved"), C("thenValue", "blockProvedText"),
                                    C("elseValue", "blockBluffText"))),
                      C("arg1", "blockChallengerName"), C("arg2", "blockerName"), C("arg3", "blockRoleName")),
        }),
] + _back_block, skip=SKIP_NO_BLOCK + [NOT(C("arg", "blockChallenged"))])

block_stands = group("Block stands", [
    act("emptyAction", svc=[var("actionAlive", False)]),
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True},
        cached_={"to": "players", "image": "blockRole"},
        computed={"header": fmt("blockStandsHeader", C("arg1", "actorName"))}),
], skip=SKIP_NO_BLOCK + [cached("blockChallenged")])

SKIP_ACTION_DEAD = [NOT(C("arg", "actionAlive"))]

resolve_coins = group("Resolve: coins", [
    act("emptyAction", svc=[var("gain", obj_get("gainByAction", C("value", "action"), P("defaultValue", 0)))]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "actorList"), C("arg2", "gain")])}),
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True},
        cached_={"to": "players", "image": "bannerImg"},
        computed={"header": fmt("coinsHeader", C("arg1", "actorName"), C("arg2", "gain"))}),
], skip=SKIP_ACTION_DEAD + [NOT(X("arg", S("contains", C("list", "coinActions"), C("element", "action"))))])

resolve_audit = group("Resolve: audit", [
    act("emptyAction", svc=[
        var("stealAmt", S("minValue", X("list", S("createList", P("arg1", 2),
                                                    X("arg2", S("getPlayerScore", C("playerId", "target"))))))),
        var("stealLoss", S("negate", C("arg", "stealAmt"))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "actorList"), C("arg2", "stealAmt")])}),
    act("updateScore", computed={"scores": score_entry(["list", "delta"], [C("arg1", "targetList"), C("arg2", "stealLoss")])}),
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True, "image": "auditor"},
        cached_={"to": "players"},
        computed={"header": fmt("auditHeader", C("arg1", "actorName"), C("arg2", "targetName"), C("arg3", "stealAmt"))}),
], skip=SKIP_ACTION_DEAD + [cached("targetDead"), neq(C("arg1", "action"), P("arg2", "auditor"))])

resolve_attack = group("Resolve: hit or takeover", [
    act("emptyAction", svc=[
        var("pendingLoser", cached("target")),
        var("isHit", eq(C("arg1", "action"), P("arg2", "fixer"))),
    ]),
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True},
        cached_={"to": "players"},
        computed={
            "image": S("ifElse", C("condition", "isHit"), P("thenValue", "fixer"), P("elseValue", "b_takeover")),
            "header": S("formatString",
                        X("format", S("ifElse", C("condition", "isHit"), C("thenValue", "hitHeader"),
                                      C("elseValue", "takeoverHeader"))),
                        C("arg1", "actorName"), C("arg2", "targetName")),
        }),
], skip=SKIP_ACTION_DEAD + [cached("targetDead"),
                           NOT(X("arg", S("contains", C("list", "attackActions"), C("element", "action"))))])

resolve_exchange = group("Resolve: reshuffle", [
    act("dealDeck", preset={"deck": COURT, "qnt": 2, "sortBy": "weight", "order": "asc"},
        cached_={"targets": "actorList"}),
    act("playCards",
        preset={"minCards": 2, "maxCards": 2, "facedown": True, "playable": "availableCards", "target": COURT,
                "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
                "aiBotContext.enabled": True, "aiBotContext.summary": AI_SUMMARY,
                "aiBotContext.goal": AI_EXCHANGE_GOAL},
        cached_={"actor": "actor", "playList.0": "actorList", "playableInclude.cards": "execNames"},
        computed={
            "notification": fmt("exchangePrompt", C("arg1", "actorName")),
            "duration": connected_duration("actor", EXCHANGE_SECONDS),
        },
        post="playMultipleCards"),
    act("shuffleDeck", preset={"deck": COURT}),
    act("createNotification", preset={"duration": 3, "isAnnounceOnly": True, "image": "headhunter"},
        cached_={"to": "players"},
        computed={"header": fmt("exchangeHeader", C("arg1", "actorName"))}),
], skip=SKIP_ACTION_DEAD + [neq(C("arg1", "action"), P("arg2", "headhunter"))])

turn_end = group("Turn end", [
    act("removeAllHighlights"),
    OUT_BORDERS,
] + CLEAR_BOARD + [
    act("emptyAction", svc=[
        var("turnIdx", S("remainder", X("arg1", S("inc", C("arg", "turnIdx"))), C("arg2", "numPlayers"))),
        var("isActionLoop", gt(X("arg1", S("listLength", C("list", "alive"))), P("arg2", 1))),
    ]),
])

# the claim window reuses window_setup's dict step; its responders etc. are set in "Announce and pay"
claim_legal_cards = window_setup("Responses", SKIP_NO_CLAIM_WINDOW,
                                 responders=cached("othersAlive"),
                                 resp_others=obj_get("respOthersByAction", C("value", "action"),
                                                     C("defaultValue", "respAllowOnly")),
                                 resp_target=obj_get("respTargetByAction", C("value", "action"),
                                                     C("defaultValue", "respOthers")),
                                 prompt=cached("reactPrompt"))
turn_loop = [
    turn_setup,
    choose_move,
    choose_target,
    announce,
    *claim_legal_cards,
    *claim_window,
    challenge_resolve,
    lose_exec_group("A"),
    *block_chance,
    block_declared,
    *block_counter,
    block_resolve,
    block_stands,
    lose_exec_group("B"),
    resolve_coins,
    resolve_audit,
    resolve_attack,
    lose_exec_group("C"),
    resolve_exchange,
    group("Turn end: move card back", [
        act("moveCards", preset={"type": "deck", "to": MOVE_POOL},
            cached_={"cardType": "moveTypes"}, computed={"from": videobox_of(C("arg1", "actor"))}),
    ], skip=[SKIP_TURN]),
    return_responses("Turn end: cards back", [SKIP_TURN], keep_vars=()),
    turn_end,
]

# ── round end, rematch vote ─────────────────────────────────────────────────
game_over = group("Round over", [
    act("emptyAction", svc=[
        var("winnerName", S("listToString", X("list", S("getPlayerNamesByIds", C("ids", "alive"))))),
    ]),
    act("updateScore", computed={"scores": score_entry(["list", "delta", "secondScore"],
                                                       [C("arg1", "alive"), P("arg2", 1), P("arg3", True)])}),
    act("animateBox", preset={"animation": "winner", "sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False},
        cached_={"userIds": "alive", "playList.0": "players"}),
    act("createNotification", preset={"duration": 8}, cached_={"to": "players", "image": "bannerImg"},
        computed={
            "header": fmt("gameOverHeader", C("arg1", "winnerName")),
            "text": fmt("gameOverText", C("arg1", "winnerName"), C("arg2", "gameNum")),
        },
        svc=[var("gameNum", S("inc", C("arg", "gameNum")))]),
    act("removeWidget", preset={"id": "GenericCardWidget"}),
])

# End-of-round host vote - emeralds.json, hoisted the way willpower.json does it.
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
    act("updateScore", computed={"scores": score_entry(["list", "score", "secondScore"],
                                                       [C("arg1", "players"), P("arg2", 0), P("arg3", True)])}),
], skip=[NOT(C("arg", "reset"))])

end_game = group("End game", [], check_win=True)

game_loop = [
    tutorial_group,
    setup_board,
    rematch_reset,
    new_game,
    turn_loop,
    game_over,
    play_again_vote,
    reset_scores,
    end_game,
]

# ── post game ───────────────────────────────────────────────────────────────
post_game = [
    act("hideAllPlayersHands"),
    act("setImagesRow", preset={"maxHeight": 10, "images": ["transparent"]}),
    act("createNotification",
        preset={"image": "winner", "duration": 10},
        cached_={"to": "players"},
        computed={"header": S(
            "formatString", C("format", "winnerHeaderFmt"), C("arg1", "winner"),
            X("arg2", S("ifElse",
                        X("condition", eq(X("arg1", S("listLength", C("list", "alive"))), P("arg2", 1))),
                        C("thenValue", "winsWord"), C("elseValue", "shareWinWord"))))}),
    act("endClip"),
]

game = {
    "gameInitOptions": game_init,
    "visualSettings": visual_settings,
    "beforeLoopActions": before_loop,
    "gameLoop": game_loop,
    "winCondition": {},
    "playersWinCondition": {
        "gameOverCondition": NOT(C("arg", "playAgain")),
        "winners": S("getPlayerNamesByIds", C("ids", "alive")),
    },
    "winnersInfo": {"userIds": cached("alive")},
    "postGameActions": post_game,
}

# Ankit's play-test conventions (2026-09-27): scripts/review_patterns.py
__import__("sys").path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from review_patterns import apply as review_apply
game = review_apply(game, {})
json.dump(game, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
