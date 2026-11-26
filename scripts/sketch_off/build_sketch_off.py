#!/usr/bin/env python3
"""Generate game_jsons/sketch_off.json (+ _describe.json) — the Pictionary game.

Sketch Off. 2-24 players.

  4+ players : two teams (Red / Blue, Fishbowl colors). Teams alternate turns.
               One player on the active team volunteers to be the Drawer, picks
               one of three private prompts, and draws on the whiteboard while
               their team shouts guesses. The Drawer grades the turn; 10 points
               to the whole team if they got it. Three turns each, then a
               play-again vote.
  2-3 players: no teams. Anyone can volunteer to draw and EVERYONE scores if the
               word is guessed — the group is playing against the game.

Nothing here is hand-edited downstream: rerun this script to change the game.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from prompts import PROMPTS  # noqa: E402

OUT = os.path.join(ROOT, "game_jsons", "sketch_off.json")
OUT_DESCRIBE = os.path.join(ROOT, "game_jsons", "sketch_off_describe.json")

BANNER = "https://res.cloudinary.com/liars-club/image/upload/images/sketch_off/banner_16x9.png"
WALLPAPER = "https://res.cloudinary.com/liars-club/image/upload/images/sketch_off/wallpaper.jpg"

RED = "#D83232"
BLUE = "#4EC1D0"
BG = "#f7f3ea"        # the doodle pattern's cream
INK = "#20505f"       # its dark teal
TURNS_PER_SET = 6     # 3 turns for Red + 3 for Blue

LIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/like.svg"
DISLIKE = "https://res.cloudinary.com/liars-club/image/upload/icons/dislike.svg"
ICON_1 = "https://res.cloudinary.com/liars-club/image/upload/icons/one.svg"
ICON_2 = "https://res.cloudinary.com/liars-club/image/upload/icons/two.svg"
ICON_3 = "https://res.cloudinary.com/liars-club/image/upload/icons/three.svg"
PLAIN = {"backgroundColor": "#D3D3D3", "boxIconColor": "#D3D3D3", "textColor": "black"}


# ─── selector / payload helpers ───────────────────────────────────────────────

def p(name, type_, value):
    return {"name": name, "type": type_, "value": value}


def sel(selector, *params):
    out = {"selector": selector}
    if params:
        out["params"] = list(params)
    else:
        out["params"] = []
    return out


def pre(name, value):
    return p(name, "preset", value)


def cac(name, value):
    return p(name, "cached", value)


def com(name, value):
    return p(name, "computed", value)


def cv(name):
    """getCachedValue(name) — for a saveValueInCache value that copies a var."""
    return sel("getCachedValue", pre("name", name))


def ifelse(cond, then, els):
    return sel("ifElse", cond, then, els)


def action(key, preset=None, cached=None, computed=None, save=None, skip=None, post=None):
    a = {"key": key}
    if skip is not None:
        a["skipCondition"] = skip
    payload = {}
    if preset:
        payload["preset"] = preset
    if cached:
        payload["cached"] = cached
    if computed:
        payload["computed"] = computed
    if payload:
        a["payload"] = payload
    if post is not None:
        a["postHandler"] = post
    if save is not None:
        a["saveValueInCache"] = save
    return a


GROUP_FIELD_ORDER = ["name", "turnPlayersToSpectators", "turnSpectatorsToPlayers",
                     "skipCondition", "repeat", "parallel", "checkWinCondition", "actions"]


def group(name, actions, skip=None, **flags):
    g = dict(flags)
    g["name"] = name
    if skip is not None:
        g["skipCondition"] = skip
    g["actions"] = actions
    return {k: g[k] for k in GROUP_FIELD_ORDER if k in g}


def save(name, value):
    return {"name": name, "value": value}


NOT = lambda arg: sel("logicalNOT", cac("arg", arg) if isinstance(arg, str) else com("arg", arg))  # noqa: E731
IS = lambda name: sel("getCachedValue", pre("name", name))  # noqa: E731


def eq_cached(var, literal):
    return sel("equals", cac("arg1", var), pre("arg2", literal))


def list_len(var):
    return sel("listLength", cac("list", var))


def one(var):
    """createList(cached var) — wrap a scalar player id as a list."""
    return sel("createList", cac("arg1", var))


# ─── strings ──────────────────────────────────────────────────────────────────

# Same palette Sound Act Draw ships (proven on the whiteboard), reordered.
DRAW_COLORS = ["black", "red", "orange", "gold", "green", "aqua",
               "blue", "purple", "pink", "brown", "coral"]

STRINGS = {
    "bannerImg": "banner",
    "wallpaperImg": "wallpaper",

    # tutorial / welcome
    "welcomeHeader": "Welcome to Sketch Off!",
    "inAMomentTell": ("<b>($1)</b> - in a moment, tell me whether you want Ludio to teach "
                      "your group how to play Sketch Off!"),
    "tutorialModeTitle": "Tutorial mode",
    "whoNeedsTutorialQuestion": ("($1), who needs the tutorial? Click on the players or "
                                 "select from the middle."),
    "everybodyNobodyTargets": ["Everybody!", "Nobody!"],
    "everybodyNobodyOptions": {
        "Everybody!": dict(PLAIN, icon=LIKE, widgetIconColor="green"),
        "Nobody!": dict(PLAIN, icon=DISLIKE, widgetIconColor="red"),
    },
    "tut1Header": "One person draws, everyone else guesses",
    "tut1Text": ("Each turn, one player volunteers to be the <b>Drawer</b>. They are shown "
                 "<b>three secret words</b> and pick one, then get a whiteboard and about "
                 "90 seconds to draw it."),
    "tut2Header": "No letters, no numbers, no talking",
    "tut2Text": ("The Drawer draws only - no words, letters, numbers or gestures. Everyone "
                 "guessing just shouts answers out loud. There is no wrong guess, so shout "
                 "early and shout often!"),
    "tut3Header": "The Drawer calls it",
    "tut3Text": ("The moment someone gets it, the Drawer hits <b>Submit</b> to stop the clock, "
                 "then says whether the word was guessed. Getting it is worth <b>10 points</b> "
                 "(honor system - be honest!)."),
    "tut4HeaderTeams": "Red vs Blue, three turns each",
    "tut4TextTeams": ("You are on the <b>Red</b> or <b>Blue</b> team and the teams take turns. "
                      "Only the Drawer's own team can score, so save your guesses for your turn. "
                      "After three turns each you can keep playing or stop."),
    "tut4HeaderSolo": "You are all on the same side",
    "tut4TextSolo": ("With a small group there are no teams - <b>everyone</b> scores when the "
                     "word gets guessed, so you are all playing against the game. Six turns, "
                     "then you can keep going or stop."),

    # volunteering
    "volunteerTitle": "Who's drawing?",
    "fmtWhoDraws": "($1), who wants to be the Drawer this turn?",
    "meTargets": ["ME!"],
    "meOptions": {"ME!": dict(PLAIN, icon=LIKE, widgetIconColor="green")},

    # picking a word
    "promptTitle": "Pick your word",
    "promptQuestion": "Pick the word you want to draw - only you can see these.",
    "fmtYourWord": "You're drawing: ($1)",

    # drawing
    "fmtDrawing": ("($1) is drawing! ($2) - shout out your guesses. ($1), hit Submit as soon "
                   "as someone gets it."),

    # grading
    "gradeTitle": "Did they get it?",
    "fmtDidTheyGet": "($1) - did they guess your word?",
    "gotItTargets": ["We got it!", "We didn't get it"],
    "gotItOptions": {
        "We got it!": dict(PLAIN, icon=LIKE, widgetIconColor="green"),
        "We didn't get it": dict(PLAIN, icon=DISLIKE, widgetIconColor="red"),
    },
    "fmtScored": "<b>($1) - 10 points!</b>",
    "nobodyGotIt": "Nobody got it - no points this turn.",
    "fmtWordWas": "The word was: ($1)",

    # play again
    "playAgainTitle": "PLAY AGAIN?",
    "playAgainQuestion": "Would you like to keep playing?",
    "playAgainTargets": ["Reset scores", "Keep scores", "I'M SO DONE"],
    "playAgainOptions": {
        "Keep scores": dict(PLAIN, icon=LIKE, widgetIconColor="green"),
        "Reset scores": dict(PLAIN, icon=LIKE, widgetIconColor="blue"),
        "I'M SO DONE": dict(PLAIN, icon=DISLIKE, widgetIconColor="red"),
    },

    # data
    "prompts": PROMPTS,
    "drawColors": DRAW_COLORS,
    "teamLabels": {"red": "Red", "blue": "Blue", "all": "Everyone"},
}


# ─── gameInitOptions ──────────────────────────────────────────────────────────

def role(rid, name, description, team, avatar):
    return {"roleInfo": {"id": rid, "name": name, "description": description,
                         "avatar": avatar, "team": team, "prefix": "a "},
            "isRequired": False}


AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
RED_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/tomato_sl45qd.jpg"
BLUE_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/blueberry_lyvnxr.jpg"

GAME_INIT = {
    "allowRecorder": True,
    "allowSpectatorBecomePlayer": True,
    "allowPlayerBecomeSpectator": True,
    "useDefaultRoles": True,
    "roleConfirmation": False,
    "minPlayers": 2,
    "maxPlayers": 24,
    "preferredPlayersQnt": [6, 8, 10],
    "notChangeLayoutAfterGame": True,
    "time": 20,
    "teams": {
        "red": {"id": "red", "name": "Red Team", "description": "The Red team",
                "color": RED, "roles": ["redPlayer", "redDrawer"]},
        "blue": {"id": "blue", "name": "Blue Team", "description": "The Blue team",
                 "color": BLUE, "roles": ["bluePlayer", "blueDrawer"]},
        "all": {"id": "all", "name": "All", "description": "Everyone",
                "color": "", "roles": ["player", "allDrawer"]},
    },
    "roles": [
        {"roleInfo": {"id": "player", "name": "Player",
                      "description": "You draw, you guess, you win 😎",
                      "avatar": AVATAR, "team": "all", "prefix": "a "},
         "isRequired": False, "isDefaultRole": True},
        role("redPlayer", "Red Player", "You're on team Red!", "red", RED_AVATAR),
        role("bluePlayer", "Blue Player", "You're on team Blue!", "blue", BLUE_AVATAR),
        role("redDrawer", "Red Drawer", "", "red", ""),
        role("blueDrawer", "Blue Drawer", "", "blue", ""),
        role("allDrawer", "Drawer", "", "all", ""),
    ],
    "rolesPreset": {},
    "images": {
        "banner": {"url": BANNER},
        "wallpaper": {"url": WALLPAPER},
        "transparent": {"url": "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"},
        "winner": {"url": "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"},
    },
    "animations": {
        "celebrate": "https://lottie.host/0f017a81-c14e-4aaa-945f-9d6be0890808/ArBdeOOodk.json",
    },
    "soundboard": {
        "default": {
            "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            "success": "https://res.cloudinary.com/liars-club/video/upload/audio/avalon/sounds/success.mp3",
            "points": "https://res.cloudinary.com/liars-club/video/upload/audio/treasure.mp3",
            "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
        },
    },
    "strings": {"Default": STRINGS},
}

VISUAL = {
    "backgroundColor": BG,
    "borderColor": INK,
    "textColor": INK,
}


# ─── beforeLoopActions ────────────────────────────────────────────────────────

HOST_SNIPPET = ifelse(
    com("condition", sel("contains",
                         com("list", sel("allPlayers")),
                         com("element", sel("getHostPlayerId")))),
    com("thenValue", sel("createList", com("arg1", sel("getHostPlayerId")))),
    com("elseValue", sel("createList", com("arg1", sel(
        "selectElement", com("list", sel("allPlayers")), pre("index", 0))))),
)

TUTORIAL_VOTE = action(
    "createMixVote",
    preset={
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
    cached={
        "actors": "host",
        "point.targets": "players",
        "point.answersQuantity": "numPlayers",
        "title": "tutorialModeTitle",
        "poll.targets": "everybodyNobodyTargets",
        "pollVoteTargetsOptions": "everybodyNobodyOptions",
    },
    computed={
        "question": sel("formatString",
                        cac("format", "whoNeedsTutorialQuestion"),
                        com("arg1", sel("getPlayerNameById", cac("id", "host.0")))),
    },
    save=[
        save("voteResult", cv("lastActionResult.voteResult")),
        save("learners", ifelse(
            com("condition", sel("contains", cac("list", "players"), cac("element", "voteResult.0"))),
            cac("thenValue", "voteResult"),
            com("elseValue", ifelse(
                com("condition", sel("contains", cac("list", "voteResult"),
                                     cac("element", "everybodyNobodyTargets.0"))),
                cac("thenValue", "players"),
                pre("elseValue", []))))),
        save("tutorial", sel("greaterThan", com("arg1", list_len("learners")), pre("arg2", 0))),
    ],
)


def before_loop():
    return [
        action("changeBackground", cached={"image": "wallpaperImg"}),
        action("emptyAction", save=[
            save("players", sel("allPlayers")),
            save("numPlayers", list_len("players")),
            # Frozen for the life of the game: a 4-player game stays a team game
            # even if it drops to 3, so nobody gets re-rolled mid-round.
            save("teamMode", sel("greaterThan", cac("arg1", "numPlayers"), pre("arg2", 3))),
            save("turn", 1),
            save("playAgain", True),
            save("reset", False),
            save("gotIt", False),
            save("currentMinScore", 0),
            save("redScore", 0),
            save("blueScore", 0),
            save("winner", ""),
            # starts on "blue" so the first flip lands on Red
            save("currentTeam", "blue"),
            save("lastDrawers", {"red": "NONE", "blue": "NONE", "all": "NONE"}),
            save("drawer", "NONE"),
            save("chosenPrompt", ""),
            save("shuffledPlayers", sel("shuffleList", cac("list", "players"))),
            save("divideIndex", sel("integerDivide", cac("arg1", "numPlayers"), pre("arg2", 2))),
            save("redTeam", sel("sublist", cac("list", "shuffledPlayers"),
                                pre("start", 0), cac("end", "divideIndex"))),
            save("blueTeam", sel("sublist", cac("list", "shuffledPlayers"),
                                 cac("start", "divideIndex"))),
            save("unusedPrompts", sel("shuffleList", cac("list", "prompts"))),
        ]),
        action("showScore", preset={"order": "highest"},
               cached={"from": "players", "to": "players"}),
        action("emptyAction", save=[save("host", HOST_SNIPPET)]),
        action("createNotification",
               preset={"duration": 8},
               cached={"header": "welcomeHeader", "image": "bannerImg", "to": "players"},
               computed={"text": sel(
                   "formatString",
                   cac("format", "inAMomentTell"),
                   com("arg1", sel("listToString", com("list", sel(
                       "getPlayerNamesByIds", cac("ids", "host"))))))}),
        TUTORIAL_VOTE,
    ]


# ─── gameLoop ─────────────────────────────────────────────────────────────────

def tutorial_group():
    def note(header_key, text_key, **extra):
        return action("createNotification",
                      preset=dict({"duration": 9}, **extra),
                      cached=dict({"to": "learners"},
                                  header=header_key, text=text_key))

    # The fourth card differs by mode; both are computed off teamMode.
    mode_card = action(
        "createNotification",
        preset={"duration": 9},
        cached={"to": "learners"},
        computed={
            "header": ifelse(cac("condition", "teamMode"),
                             cac("thenValue", "tut4HeaderTeams"),
                             cac("elseValue", "tut4HeaderSolo")),
            "text": ifelse(cac("condition", "teamMode"),
                           cac("thenValue", "tut4TextTeams"),
                           cac("elseValue", "tut4TextSolo")),
        })

    return group(
        "Tutorial",
        [note("tut1Header", "tut1Text", image="banner"),
         note("tut2Header", "tut2Text"),
         note("tut3Header", "tut3Text"),
         mode_card,
         action("emptyAction", save=[save("tutorial", False)])],
        skip=[NOT("tutorial")])


def set_teams_group():
    """Roles / colors / layout. Team mode only, first pass only."""
    skip = [sel("logicalOR",
                com("arg1", sel("greaterThan", cac("arg1", "gameLoopIndex"), pre("arg2", 0))),
                com("arg2", NOT("teamMode")))]
    return group("Set teams", [
        action("setRole", preset={"roleId": "redPlayer"}, cached={"playerId": "redTeam"}),
        action("setRole", preset={"roleId": "bluePlayer"}, cached={"playerId": "blueTeam"}),
        action("removeAllHighlights"),
        action("highlightPlayers", preset={"color": RED}, cached={"listOfPlayers": "redTeam"}),
        action("highlightPlayers", preset={"color": BLUE}, cached={"listOfPlayers": "blueTeam"}),
        action("changeLayout", preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50},
               cached={"top": "redTeam", "bottom": "blueTeam"}),
    ], skip=skip)


def vertical_layout_group():
    """No teams to stack, but still go vertical — bare HIGHLIGHT/VERTICAL with no
    top/bottom, the way Contour and Caption Contraption do it."""
    skip = [sel("logicalOR",
                com("arg1", sel("greaterThan", cac("arg1", "gameLoopIndex"), pre("arg2", 0))),
                cac("arg2", "teamMode"))]
    return group("Vertical layout", [
        action("changeLayout",
               preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50}),
    ], skip=skip)


def whose_turn_group():
    return group("Whose turn", [
        action("emptyAction", save=[
            save("currentTeam", ifelse(
                cac("condition", "teamMode"),
                com("thenValue", ifelse(com("condition", eq_cached("currentTeam", "red")),
                                        pre("thenValue", "blue"), pre("elseValue", "red"))),
                pre("elseValue", "all"))),
            save("teamLabel", sel("getCachedObjectValue",
                                  pre("objectName", "teamLabels"),
                                  cac("value", "currentTeam"),
                                  pre("defaultValue", "Everyone"))),
            save("teamMembers", sel("getPlayersFromTeam", cac("teamId", "currentTeam"))),
            # a team can empty out if everyone on it drops to spectator
            save("teamMembersSafe", ifelse(
                com("condition", sel("greaterThan", com("arg1", list_len("teamMembers")),
                                     pre("arg2", 0))),
                cac("thenValue", "teamMembers"),
                cac("elseValue", "players"))),
            save("lastDrawer", sel("getCachedObjectValue",
                                   pre("objectName", "lastDrawers"),
                                   cac("value", "currentTeam"),
                                   pre("defaultValue", "NONE"))),
            save("candidatePool", sel("listsSubtract",
                                      cac("list1", "teamMembersSafe"),
                                      com("list2", one("lastDrawer")))),
            # if excluding last turn's Drawer leaves nobody, let them go again
            save("candidates", ifelse(
                com("condition", sel("greaterThan", com("arg1", list_len("candidatePool")),
                                     pre("arg2", 0))),
                cac("thenValue", "candidatePool"),
                cac("elseValue", "teamMembersSafe"))),
        ]),
    ])


def volunteer_group():
    return group("Volunteer to draw", [
        action(
            "createVote",
            # Untimed: it waits until somebody claims the pen.
            preset={"type": "target_poll", "terminationCondition": "get_needed_votes",
                    "neededVotes": 1, "showResultInRealTime": True,
                    "showResultDuration": 2, "oneClick": True},
            cached={"actors": "candidates", "title": "volunteerTitle",
                    "targets": "meTargets", "pollVoteTargetsOptions": "meOptions"},
            computed={"question": sel("formatString", cac("format", "fmtWhoDraws"),
                                      cac("arg1", "teamLabel"))},
            save=[
                save("voters", cv("lastActionResult.answersVoters")),
                save("drawer", sel(
                    "selectElement",
                    com("list", sel("getCachedObjectValue",
                                    pre("objectName", "voters"),
                                    cac("value", "meTargets.0"),
                                    com("defaultValue", sel("randomElementsList",
                                                            cac("list", "candidates"),
                                                            pre("length", 1))))),
                    pre("index", 0))),
                save("lastDrawers", sel("setCachedObjectFieldValue",
                                        pre("objectName", "lastDrawers"),
                                        cac("fieldName", "currentTeam"),
                                        cac("value", "drawer"))),
                save("drawerList", one("drawer")),
            ]),
        action("showFakeRole",
               cached={"from": "drawer", "to": "players"},
               computed={"roleId": sel("formatString", pre("format", "($1)Drawer"),
                                       cac("arg1", "currentTeam"))}),
    ])


DRAWER_CONNECTED = sel("contains",
                       com("list", sel("allConnectedUsers")),
                       cac("element", "drawer"))


def pick_prompt_group():
    return group("Pick a word", [
        action("emptyAction", save=[
            # top the bank up before it can run dry
            save("promptPool", ifelse(
                com("condition", sel("greaterThan", com("arg1", list_len("unusedPrompts")),
                                     pre("arg2", 2))),
                cac("thenValue", "unusedPrompts"),
                com("elseValue", sel("shuffleList", cac("list", "prompts"))))),
            save("promptChoices", sel("sublist", cac("list", "promptPool"),
                                      pre("start", 0), pre("end", 3))),
            save("unusedPrompts", sel("sublist", cac("list", "promptPool"), pre("start", 3))),
        ]),
        # Payload shape copied from Lexicon's "master picks one of three words"
        # vote, which is the same mechanic and is live. The one addition is a
        # pollVoteTargetsOptions dict built at runtime — the prompts differ every
        # turn, so the styling has to be keyed off promptChoices rather than a
        # static strings entry.
        action(
            "createVote",
            preset={"type": "target_poll", "terminationCondition": "get_all_votes",
                    "showResultInRealTime": False, "showResultDuration": 1,
                    "showResultDelay": 0, "duration": 30,
                    "private": True, "hideOptionsFromNonActors": True,
                    "suppressHistory": True},
            cached={"actors": "drawerList", "title": "promptTitle",
                    "question": "promptQuestion", "targets": "promptChoices"},
            computed={"pollVoteTargetsOptions": sel(
                "createDict",
                cac("keys", "promptChoices"),
                com("values", sel("createList",
                                  pre("arg1", dict(PLAIN, icon=ICON_1, widgetIconColor="green")),
                                  pre("arg2", dict(PLAIN, icon=ICON_2, widgetIconColor="blue")),
                                  pre("arg3", dict(PLAIN, icon=ICON_3, widgetIconColor="purple")))))},
            save=[
                save("chosenPrompt", sel(
                    "selectElement",
                    com("list", sel("append", cac("list", "lastActionResult.voteResult"),
                                    cac("element", "promptChoices.0"))),
                    pre("index", 0))),
            ]),
        # History-only, so the Drawer can scroll back to their word mid-drawing
        # without a popup covering the whiteboard.
        action("createNotification",
               preset={"duration": 1, "isAnnounceOnly": True},
               cached={"to": "drawerList"},
               computed={"header": sel("formatString", cac("format", "fmtYourWord"),
                                       cac("arg1", "chosenPrompt"))}),
    ])


def draw_group():
    return group("Draw it", [
        action(
            "createDrawing",
            preset={"terminationCondition": "get_all", "vertical": True, "capture": False,
                    "tools": ["pen", "eraser", "circle", "circleFill", "rect", "rectFill"],
                    "sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False},
            cached={"actors": "drawerList", "colors": "drawColors", "playList.0": "players"},
            computed={
                "duration": ifelse(com("condition", DRAWER_CONNECTED),
                                   pre("thenValue", 90), pre("elseValue", 1)),
                "question": sel("formatString",
                                cac("format", "fmtDrawing"),
                                com("arg1", sel("getPlayerNameById", cac("id", "drawer"))),
                                cac("arg2", "teamLabel")),
            }),
    ])


def grade_group():
    return group("Did they get it", [
        action(
            "createVote",
            # Untimed: the turn does not move on until the Drawer grades it.
            preset={"type": "target_poll", "terminationCondition": "get_all_votes",
                    "showResultInRealTime": True, "showResultDuration": 2, "oneClick": True},
            cached={"actors": "drawerList", "title": "gradeTitle",
                    "targets": "gotItTargets", "pollVoteTargetsOptions": "gotItOptions"},
            computed={
                "question": sel("formatString", cac("format", "fmtDidTheyGet"),
                                com("arg1", sel("getPlayerNameById", cac("id", "drawer")))),
            },
            save=[
                save("gotIt", sel("contains", cac("list", "lastActionResult.voteResult"),
                                  cac("element", "gotItTargets.0"))),
            ]),
    ])


def score_group():
    return group("Score the turn", [
        action("emptyAction",
               preset={"sounds.list": ["soundboard.points"], "delay": 1},
               cached={"playList.0": "players"}),
        action("animateBox", preset={"animation": "celebrate"},
               cached={"userIds": "teamMembersSafe"}),
        action("updateScore", computed={"scores": sel(
            "createList",
            com("arg1", sel("createDict",
                            pre("keys", ["list", "delta"]),
                            com("values", sel("createList",
                                              cac("arg1", "teamMembersSafe"),
                                              pre("arg2", 10))))))}),
        action("emptyAction", save=[
            save("redScore", ifelse(
                com("condition", sel("logicalAND",
                                     cac("arg1", "teamMode"),
                                     com("arg2", eq_cached("currentTeam", "red")))),
                com("thenValue", sel("add", cac("arg1", "redScore"), pre("arg2", 10))),
                cac("elseValue", "redScore"))),
            save("blueScore", ifelse(
                com("condition", sel("logicalAND",
                                     cac("arg1", "teamMode"),
                                     com("arg2", eq_cached("currentTeam", "blue")))),
                com("thenValue", sel("add", cac("arg1", "blueScore"), pre("arg2", 10))),
                cac("elseValue", "blueScore"))),
        ]),
    ], skip=[NOT("gotIt")])


def reveal_group():
    return group("Reveal the word", [
        action("createNotification",
               preset={"duration": 7},
               cached={"to": "players"},
               computed={
                   # Header carries the word; <b> only renders in `text`, so the
                   # header stays plain and the scoring line takes the bold.
                   "header": sel("formatString", cac("format", "fmtWordWas"),
                                 cac("arg1", "chosenPrompt")),
                   "text": ifelse(
                       cac("condition", "gotIt"),
                       com("thenValue", sel("formatString", cac("format", "fmtScored"),
                                            cac("arg1", "teamLabel"))),
                       cac("elseValue", "nobodyGotIt")),
               }),
    ])


TEAM_WINNER = ifelse(
    com("condition", sel("greaterThan", cac("arg1", "redScore"), cac("arg2", "blueScore"))),
    pre("thenValue", "Team Red"),
    com("elseValue", ifelse(
        com("condition", sel("greaterThan", cac("arg1", "blueScore"), cac("arg2", "redScore"))),
        pre("thenValue", "Team Blue"),
        pre("elseValue", "Both teams"))))

SOLO_WINNER = sel("listToString", com("list", sel(
    "getPlayerNamesByIds", com("ids", sel("getPlayersWithMaxScore")))))

IS_TIE = ifelse(
    cac("condition", "teamMode"),
    com("thenValue", sel("equals", cac("arg1", "redScore"), cac("arg2", "blueScore"))),
    com("elseValue", sel("greaterThan",
                         com("arg1", sel("listLength",
                                         com("list", sel("getPlayersWithMaxScore")))),
                         pre("arg2", 1))))


def advance_group():
    return group("End of turn", [
        action("hideRole", cached={"from": "drawer", "to": "players"}),
        action("emptyAction", save=[
            save("turn", sel("inc", cac("arg", "turn"))),
            save("currentMinScore", sel("getMinCurrentScore")),
            save("tieGame", IS_TIE),
            save("winner", ifelse(cac("condition", "teamMode"),
                                  com("thenValue", TEAM_WINNER),
                                  com("elseValue", SOLO_WINNER))),
        ]),
    ])


def play_again_group():
    # turn has already been incremented, so a completed set leaves (turn-1) % 6 == 0
    skip = [NOT(sel("equals",
                    com("arg1", sel("remainder",
                                    com("arg1", sel("dec", cac("arg", "turn"))),
                                    pre("arg2", TURNS_PER_SET))),
                    pre("arg2", 0)))]
    return group("Play again", [
        action(
            "createVote",
            preset={"type": "target_poll", "terminationCondition": "get_majority",
                    "showResultInRealTime": True, "showResultDuration": 1,
                    "showResultDelay": 0, "duration": 120, "allowRevoting": True,
                    "backgroundColor": BG, "borderColor": INK, "textColor": INK},
            cached={"actors": "host", "title": "playAgainTitle",
                    "question": "playAgainQuestion", "targets": "playAgainTargets",
                    "pollVoteTargetsOptions": "playAgainOptions"},
            save=[
                save("playAgain", sel("logicalNOT", com("arg", sel(
                    "isTargetGotMajority",
                    cac("voteResult", "lastActionResult"),
                    pre("target", "I'M SO DONE"))))),
                save("reset", sel("isTargetGotMajority",
                                  cac("voteResult", "lastActionResult"),
                                  pre("target", "Reset scores"))),
            ]),
    ], skip=skip)


def reset_group():
    return group("Reset scores", [
        action("updateScore", computed={"scores": sel(
            "createItemList",
            pre("length", 1),
            com("item", sel("createDict",
                            pre("keys", ["list", "score"]),
                            com("values", sel("createList",
                                              cac("arg1", "players"),
                                              pre("arg2", 0))))))}),
        action("emptyAction", save=[save("redScore", 0), save("blueScore", 0)]),
    ], skip=[NOT("reset")])


def game_loop():
    return [
        tutorial_group(),
        set_teams_group(),
        vertical_layout_group(),
        whose_turn_group(),
        volunteer_group(),
        pick_prompt_group(),
        draw_group(),
        grade_group(),
        score_group(),
        reveal_group(),
        advance_group(),
        play_again_group(),
        reset_group(),
        group("Change players", [], turnPlayersToSpectators=True, turnSpectatorsToPlayers=True),
        group("Check win", [], checkWinCondition=True),
    ]


# ─── spectator transitions ────────────────────────────────────────────────────

def team_layout_actions():
    """Re-apply the layout after the roster changes. Vertical either way — with the
    teams stacked top/bottom when there are teams, plain vertical when there aren't."""
    return [
        action("changeLayout",
               preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50},
               cached={"top": "redTeam", "bottom": "blueTeam"},
               skip=NOT("teamMode")),
        action("changeLayout",
               preset={"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50},
               skip=IS("teamMode")),
    ]


def player_to_spectator():
    return [
        action("emptyAction", save=[
            save("players", sel("allPlayers")),
            save("numPlayers", list_len("players")),
            save("redTeam", sel("getPlayersFromTeam", pre("teamId", "red"))),
            save("blueTeam", sel("getPlayersFromTeam", pre("teamId", "blue"))),
        ]),
    ] + team_layout_actions()


def spectator_to_player():
    return [
        action("emptyAction", save=[
            save("newPlayer", cv("waitingSpectator")),
            save("players", sel("allPlayers")),
            save("numPlayers", list_len("players")),
            # join whichever team is short — Fishbowl's rule
            save("newRole", ifelse(
                cac("condition", "teamMode"),
                com("thenValue", ifelse(
                    com("condition", sel("lessThan",
                                         com("arg1", sel("listLength", com("list", sel(
                                             "getPlayersFromTeam", pre("teamId", "red"))))),
                                         com("arg2", sel("listLength", com("list", sel(
                                             "getPlayersFromTeam", pre("teamId", "blue"))))))),
                    pre("thenValue", "redPlayer"),
                    pre("elseValue", "bluePlayer"))),
                pre("elseValue", "player"))),
        ]),
        action("setRole", cached={"playerId": "newPlayer", "roleId": "newRole"}, save=[
            save("redTeam", sel("getPlayersFromTeam", pre("teamId", "red"))),
            save("blueTeam", sel("getPlayersFromTeam", pre("teamId", "blue"))),
        ]),
        action("removeAllHighlights", skip=NOT("teamMode")),
        action("highlightPlayers", preset={"color": RED},
               cached={"listOfPlayers": "redTeam"}, skip=NOT("teamMode")),
        action("highlightPlayers", preset={"color": BLUE},
               cached={"listOfPlayers": "blueTeam"}, skip=NOT("teamMode")),
        # a late joiner starts level with the lowest scorer, not on zero
        action("updateScore", computed={"scores": sel(
            "createList",
            com("arg1", sel("createDict",
                            pre("keys", ["list", "score"]),
                            com("values", sel("createList",
                                              com("arg1", one("newPlayer")),
                                              cac("arg2", "currentMinScore"))))))}),
        action("showScore", preset={"order": "highest"},
               cached={"from": "players", "to": "players"}),
    ] + team_layout_actions()


# ─── endgame ──────────────────────────────────────────────────────────────────

PLAYERS_WIN_CONDITION = {
    "gameOverCondition": sel("logicalNOT", cac("arg", "playAgain")),
    "winners": sel("getPlayerNamesByIds", com("ids", sel("getPlayersWithMaxScore"))),
}

WINNERS_INFO = {"userIds": sel("getPlayersWithMaxScore")}

POST_GAME = [
    action("removeAllHighlights"),
    action("createNotification",
           preset={"image": "winner", "backgroundColor": BG, "borderColor": INK},
           cached={"to": "players"},
           computed={"header": sel(
               "formatString",
               pre("format", "($1) ($2)!"),
               cac("arg1", "winner"),
               com("arg2", ifelse(cac("condition", "tieGame"),
                                  pre("thenValue", "share the win"),
                                  pre("elseValue", "wins"))))}),
]


# ─── describe ─────────────────────────────────────────────────────────────────

DESCRIBE = {
    "name": "Sketch Off",
    "demo": False,
    "parallel": False,
    "url": "../setups/ludio-v1-engine-setup/dist/app.output.js",
    "banner": BANNER,
    "description": {
        "summary": ("Draw it, don't say it. One player gets a secret word and a whiteboard, "
                    "their team shouts guesses, and the clock is running."),
        "description_title": "Sketch Off Overview",
        "# Players": "2-24",
        "players": "2-24",
        "Duration": "20 mins",
    },
    "rules": [
        {"name": "Basic Rules", "icon": "icon.png", "content": [
            {"title": "The idea",
             "text": ("Sketch Off is drawing charades. Each turn one player is the Drawer. "
                      "They are shown three secret words, pick one, and get a whiteboard and "
                      "about 90 seconds to draw it while everyone else shouts guesses out loud.")},
            {"title": "Volunteering",
             "text": ("Nobody is assigned - the Drawer volunteers by tapping ME! when the "
                      "prompt comes up. Whoever drew last turn sits that vote out, so the job "
                      "goes around. If nobody volunteers before the timer runs out, Ludio picks "
                      "someone at random.")},
            {"title": "What the Drawer may do",
             "text": ("Draw, and nothing else. No letters, no numbers, no gestures, no talking. "
                      "The whiteboard has a pen, an eraser, shapes and about ten colors - use "
                      "as much of it as you like.")},
            {"title": "What the guessers may do",
             "text": ("Shout. There is no turn order and no penalty for a wrong guess, so guess "
                      "early and guess often. Say the word out loud - you do not type anything.")},
            {"title": "Scoring",
             "text": ("The moment somebody says the word, the Drawer hits Submit to stop the "
                      "clock and then tells Ludio whether the word was guessed. If it was, "
                      "10 points. It is an honor system, so be honest. The word is revealed to "
                      "everyone either way.")},
        ]},
        {"name": "Advanced Rules", "icon": "icon.png", "content": [
            {"title": "Four or more players: Red vs Blue",
             "text": ("The group is split into two even teams and the turn passes between them. "
                      "Only the Drawer's own team scores, so hold your guesses when the other "
                      "team is up. Each team draws three times, then the host is asked whether "
                      "to keep playing.")},
            {"title": "Two or three players: everyone together",
             "text": ("With a small group there are no teams. Anyone can volunteer to draw and "
                      "EVERYONE scores when the word gets guessed, so you are all playing "
                      "against the game. Six turns, then the host is asked whether to keep going.")},
            {"title": "Joining and leaving",
             "text": ("Players can drop to spectator and spectators can join in between turns. "
                      "A new player is put on whichever team is short and starts on the current "
                      "lowest score rather than zero.")},
        ]},
        {"name": "Win Conditions", "icon": "icon.png", "content": [
            {"title": "Highest score",
             "text": ("There is no target score - the game runs until the host stops it, and "
                      "whoever is ahead at that moment wins. In team play that is the team with "
                      "more points, and a level score is a shared win. In the two or three "
                      "player game everyone is on the same score, so the group wins or shares "
                      "the win together.")},
        ]},
    ],
    "tags": ["drawing game", "played in teams", "creativity", "icebreaker"],
}


def main():
    game = {
        "gameInitOptions": GAME_INIT,
        "visualSettings": VISUAL,
        "turnPlayerToSpectatorActions": player_to_spectator(),
        "turnSpectatorToPlayerActions": spectator_to_player(),
        "beforeLoopActions": before_loop(),
        "gameLoop": game_loop(),
        "playersWinCondition": PLAYERS_WIN_CONDITION,
        "winnersInfo": WINNERS_INFO,
        "postGameActions": POST_GAME,
    }
    # No in-game tutorials since 2026-11-26 (Quick Rules replace them): strip the one this builder makes.
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '../remove_tutorials'))
    from remove_tutorials import strip_tutorial
    game = strip_tutorial(game)
    with open(OUT, "w") as f:
        json.dump(game, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(OUT_DESCRIBE, "w") as f:
        json.dump(DESCRIBE, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("wrote", OUT)
    print("wrote", OUT_DESCRIBE)


if __name__ == "__main__":
    main()
