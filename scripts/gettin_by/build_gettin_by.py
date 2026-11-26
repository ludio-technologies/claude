#!/usr/bin/env python3
"""Build Gettin' By — the game JSON and the rulebook.

  python3 scripts/gettin_by/build_cards.py       # spreadsheet -> deck (run first)
  python3 scripts/gettin_by/build_gettin_by.py   # game + describe

Writes game_jsons/gettin_by.json and gettin_by_describe.json. This script is the
source of truth: the JSON under game_jsons/ is generated, so change the game
here and re-run, never by hand.

WHAT THE GAME IS
----------------
An activity, not a contest. Every player starts with 3 of each of four
resources — Time/Energy, Home/Family, Money/Debt, Work/Job — and takes turns
drawing a card that describes a situation a family scraping by might face:

  Decision   the drawer picks one of 2-3 options; each costs (rarely gives) a resource
  Coin Toss  a Decision where one option is a gamble — heads or tails, different costs
  Chance     something just happens to the drawer
  Everyone   a Decision that every player answers for themselves at the same time

Resources are clamped to 0..3. There is no winner and no end condition: after
every 2N turns (N = players) the host is asked: keep playing, or end the game.

HOW IT IS BUILT
---------------
* State is four cache dicts, resTime/resHome/resMoney/resWork: {playerId: 0..3}.
  The visible score in each camera is the four added together.
* There is no standing board. The central widget exists only while somebody
  is choosing: the card's options are written onto cards with createCard, one
  per option deck, the widget is built around just those decks, the choice is
  a click on a deck (selectCentralWidgetDeck), and the widget is removed
  again. Both kinds of choice go through it — the drawer alone on a Decision
  or Coin Toss card, and every player at once on an Everyone card, where the
  result record {userId: deckId} says who picked what. Between turns the table
  is back to the hands alone.
* Each player's HAND is their state: exactly four resource
  cards, one per resource, each showing its value 0..3 (16 card faces in the
  deck, one set per (resource, value) with a copy per seat). When a resource
  changes, the old card is recalled to its pool and the new value's card is
  dealt in its place. Hands are open to everyone (showAllPlayersHands +
  showHand), so the whole table is the board. The cards are never played.
  The drawn situation card is read out to the table as a one-option Continue
  vote (not a notification: the table moves on when everybody has read it,
  and the old notification's duration is now the vote's timer), and the same
  text is the prompt over the options board; every createVote is vertical.
* Every option's text carries its price in parentheses (built into the deck by
  build_cards.py), so players choose with the consequence in front of them.
* The deck is never physically drawn from. getDeckCards is shuffled into a
  cached list once, and a drawIndex walks it; when it runs out it is reshuffled.
  Card fields are read off the cached card object, and the effect for a chosen
  option K is `eff_<K>_<resource>` read with getCachedObjectValue(default 0), so
  a card that omits a key simply contributes nothing.
* Each turn is one iteration of a `[]` inner loop, ended with isActionLoop after
  2N turns. Turn order is players[(loopIndex + gameLoopIndex) % N], so the first
  seat rotates round to round.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GJ = os.path.join(ROOT, "game_jsons")
DECK = json.load(open(os.path.join(GJ, "gettin_by_cards.json")))
IMAGES_PATH = os.path.join(HERE, "images.json")
IMAGES = json.load(open(IMAGES_PATH)) if os.path.exists(IMAGES_PATH) else {}

GAME = "Gettin' By"
DECK_NAME = DECK["name"]            # the deck-store script name
MIN_PLAYERS, MAX_PLAYERS = 2, 8
START_TOKENS, MAX_TOKENS = 3, 3
TURNS_PER_PLAYER_PER_ROUND = 2
REVIEW_SECONDS = 20

RESOURCES = ["time", "home", "money", "work"]
RESOURCE_LABEL = {
    "time": "Time/Energy", "home": "Home/Family",
    "money": "Money/Debt", "work": "Work/Job",
}
RES_VAR = {r: "res" + r.capitalize() for r in RESOURCES}   # resTime, resHome, ...

# A sober, warm palette — this is a serious subject, not a party game.
BG, TEXT, BORDER = "#f3e9d2", "black", "#5b3a29"
TYPE_LABEL = {
    "decision": "Decision", "everyone": "Everyone",
    "coin": "Coin Toss", "chance": "Chance",
}

# Every option, whoever is choosing it, is a card in its own deck on the
# central widget. The letters are identifiers, not copy: they label the decks
# and they are the letters the Everyone summary reports back. OPT_BG shades the
# card so the three options are told apart at a glance.
OPT_DECKS = ["opt_a", "opt_b", "opt_c"]
OPT_LETTERS = ["A", "B", "C"]
OPT_BG = ["#e8dcc4", "#d9cfb6", "#cabfa4"]
OPT_DISCARD = "opt_used"
# The options stack one per row (dimensions = [numOptions, 1]), so each card is
# a wide landscape strip: createCard renders 600px tall and ratio × 600 wide.
CARD_RATIO = 2   # a plain int: the API returns 2.0 as 2 and the round-trip check trips
# Options run to ~175 characters at the longest. Across 1200px of card that is
# a 60px font (10% of the height) over about five lines — the wide shape is
# what buys the bigger type. The widget enlarges a card on hover regardless.
OPT_FONT_PERCENT = 10
# After the clicking, the chosen deck is lit up and held, so the table sees
# what was picked before the board goes away.
CHOSEN_COLOUR = "#c9a87c"        # light brown, lighter than the wood behind it
CHOSEN_SECONDS = 3

WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
TRANSPARENT = "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"
AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"
CARDBACK = "https://res.cloudinary.com/liars-club/image/upload/pirate_cardback_cii39m.png"
ICON = "https://res.cloudinary.com/liars-club/image/upload/icons/"



# --------------------------------------------------------------------- DSL
class Cached(str):
    """Marks a string as a cache reference rather than a literal."""


def C(name):
    return Cached(name)


def _param(name, value):
    if isinstance(value, Cached):
        return {"name": name, "type": "cached", "value": str(value)}
    if isinstance(value, dict) and "selector" in value:
        return {"name": name, "type": "computed", "value": value}
    return {"name": name, "type": "preset", "value": value}


def S(_selector, **params):
    """A selector. kwargs keep their written order, which is the param order."""
    return {"selector": _selector, "params": [_param(k, v) for k, v in params.items()]}


def _split(payload):
    """Sort a flat {field: value} payload into preset / cached / computed.
    A trailing underscore is stripped, so `from_` reaches the engine as `from`."""
    preset, cached, computed = {}, {}, {}
    for k, v in payload.items():
        k = k[:-1] if k.endswith("_") else k
        if isinstance(v, Cached):
            cached[k] = str(v)
        elif isinstance(v, dict) and "selector" in v:
            computed[k] = v
        else:
            preset[k] = v
    out = {}
    for name, section in (("preset", preset), ("cached", cached), ("computed", computed)):
        if section:
            out[name] = section
    return out


def A(key, skipCondition=None, postHandler=None, saveValueInCache=None, **payload):
    act = {"key": key}
    if skipCondition is not None:
        act["skipCondition"] = _norm_skip(skipCondition)
    if payload:
        act["payload"] = _split(payload)
    if postHandler is not None:
        act["postHandler"] = postHandler
    if saveValueInCache is not None:
        act["saveValueInCache"] = saveValueInCache
    return act


def G(name, actions, skipCondition=None, repeat=None, checkWinCondition=None, **flags):
    g = {"name": name}
    for k in ("turnPlayersToSpectators", "turnSpectatorsToPlayers"):
        if k in flags:
            g[k] = flags[k]
    if skipCondition is not None:
        g["skipCondition"] = _norm_skip(skipCondition)
    if repeat is not None:
        g["repeat"] = repeat
    if checkWinCondition is not None:
        g["checkWinCondition"] = checkWinCondition
    g["actions"] = actions
    return g


def save(name, value):
    """One saveValueInCache entry. A bare cached reference is NOT valid as the
    value — the engine would store the reference text as a literal."""
    if isinstance(value, Cached):
        raise ValueError("save(%r): use getc(%r) to copy a cache var" % (name, str(value)))
    return {"name": name, "value": value}


def getc(name):
    """Read a cache var where a bare `cached` reference is not accepted: the
    top-level value of a saveValueInCache entry, a skipCondition, a repeat qnt."""
    return S("getCachedValue", name=name)


def _norm_skip(condition):
    entries = condition if isinstance(condition, list) else [condition]
    return [getc(str(e)) if isinstance(e, Cached) else e for e in entries]


def LEN(v):
    return S("listLength", list=v)


def AT(lst, index):
    return S("selectElement", list=lst, index=index)


def EQ(a, b):
    return S("equals", arg1=a, arg2=b)


def NOT(v):
    return S("logicalNOT", arg=v)


def AND(*args):
    return S("logicalAND", **{"arg%d" % (i + 1): a for i, a in enumerate(args)})


def OR(*args):
    return S("logicalOR", **{"arg%d" % (i + 1): a for i, a in enumerate(args)})


def IF(cond, then, els):
    return S("ifElse", condition=cond, thenValue=then, elseValue=els)


def fmt(template, *args):
    kw = {"format": template}
    for i, a in enumerate(args):
        kw["arg%d" % (i + 1)] = a
    return S("formatString", **kw)


def names(ids):
    return S("listToString", list=S("getPlayerNamesByIds", ids=ids))


def name_of(pid):
    return S("getPlayerNameById", id=pid)


def one(x):
    return S("createList", arg1=x)


def field(obj, name):
    return S("getObjectField", obj=obj, field=name)


def lookup(obj_name, key, default):
    return S("getCachedObjectValue", objectName=obj_name, value=key, defaultValue=default)


def set_field(obj_name, key, value):
    return S("setCachedObjectFieldValue", objectName=obj_name, fieldName=key, value=value)


# ------------------------------------------------------------ strings
# Every piece of player-facing copy is registered here and lands in
# gameInitOptions.strings.Default; actions reference it through payload.cached.
# The engine loads the chosen variant into cache before beforeLoopActions run,
# so a themed variant only has to override this dict. Two rules the validator
# enforces: a strings key must never also be a saveValueInCache target, and
# every variant must carry every key.
STRINGS = {}


def T(key, value):
    """Register a display string (or list/dict of them) and return its cached ref."""
    if key in STRINGS and STRINGS[key] != value:
        raise ValueError("strings key %r registered twice with different values" % key)
    STRINGS[key] = value
    return C(key)


def tfmt(key, template, *args):
    """formatString whose template lives in strings (param format = cached key)."""
    T(key, template)
    kw = {"format": C(key)}
    for i, a in enumerate(args):
        kw["arg%d" % (i + 1)] = a
    return S("formatString", **kw)


def timed(player, seconds):
    """Full duration for a connected actor, 1s for a disconnected one."""
    return IF(S("contains", list=S("allConnectedUsers"), element=player), seconds, 1)


def pool_deck(resource, value):
    """The pool holding copies of one resource card, e.g. pool_time_2."""
    return fmt("pool_%s_($1)" % resource, value)


# --------------------------------------------------- emeralds reference blocks
# The validator diffs these against emeralds.json, so lift them from the file
# rather than transcribing — a transcription silently rots when emeralds moves.
_EMERALDS = json.load(open(os.path.join(GJ, "emeralds.json")))


def _recolour(obj):
    """Emeralds' block with its per-action colours dropped, everything else
    verbatim. Colour lives in visualSettings for this game and nowhere else."""
    if isinstance(obj, dict):
        return {k: _recolour(v) for k, v in obj.items()
                if k not in ("backgroundColor", "borderColor", "textColor")}
    if isinstance(obj, list):
        return [_recolour(v) for v in obj]
    return obj


def emeralds_action(key, needle=None, where="beforeLoopActions"):
    found = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("key") == key and (needle is None or needle in json.dumps(o)):
                found.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(_EMERALDS[where])
    if not found:
        raise SystemExit("emeralds block not found: %s %s" % (key, needle))
    return _recolour(json.loads(json.dumps(found[0])))


def welcome():
    """Emeralds' welcome, with its copy and banner hoisted to strings — the same
    shape Enigma ships (cached header / fmtTeachMoment / bannerImg)."""
    act = emeralds_action("createNotification", needle="Welcome to Emeralds!")
    pre = act["payload"]["preset"]
    del pre["header"], pre["image"]
    T("welcomeHeader", "Welcome to %s!" % GAME)
    T("bannerImg", "banner")
    act["payload"]["cached"].update(header="welcomeHeader", image="bannerImg")
    fmt_param = act["payload"]["computed"]["text"]["params"][0]
    T("fmtTeachMoment", fmt_param["value"])
    fmt_param.update(type="cached", value="fmtTeachMoment")
    return act


def tutorial_vote():
    """Emeralds' tutorial createMixVote with title, question, poll options and
    the 'Everybody!' comparison hoisted. The validator strips exactly these
    fields from both sides before diffing against Emeralds."""
    act = emeralds_action("createMixVote")
    pre, ca = act["payload"]["preset"], act["payload"]["cached"]
    T("tutorialModeTitle", pre.pop("title"))
    T("everybodyNobodyTargets", pre.pop("poll.targets"))
    T("everybodyNobodyOptions", pre.pop("pollVoteTargetsOptions"))
    ca.update({"title": "tutorialModeTitle", "poll.targets": "everybodyNobodyTargets",
               "pollVoteTargetsOptions": "everybodyNobodyOptions"})
    q = act["payload"]["computed"]["question"]["params"][0]
    T("fmtWhoNeedsTutorial", q["value"])
    q.update(type="cached", value="fmtWhoNeedsTutorial")
    blob = json.dumps(act["saveValueInCache"])
    assert blob.count('"value": "Everybody!"') == 1
    act["saveValueInCache"] = json.loads(blob.replace(
        '{"name": "element", "type": "preset", "value": "Everybody!"}',
        '{"name": "element", "type": "cached", "value": "everybodyNobodyTargets.0"}'))
    return act


HOST_VALUE = IF(S("contains", list=C("players"), element=S("getHostPlayerId")),
                one(S("getHostPlayerId")),
                one(C("players.0")))


# ------------------------------------------------------------ resource state
def fresh_resources():
    """Every player at START_TOKENS, one entry per resource dict. The dict is
    built once into `freshTokens` and copied four times."""
    return [save("freshTokens", S("createDict", keys=C("players"),
                                   values=S("createItemList", item=START_TOKENS,
                                            length=C("numPlayers"))))] + \
           [save(RES_VAR[r], getc("freshTokens")) for r in RESOURCES]


def total_for(player):
    args = {"arg%d" % (i + 1): lookup(RES_VAR[r], player, 0) for i, r in enumerate(RESOURCES)}
    return S("sumAllElementsList", list=S("createList", **args))


def apply_effect(player, key_var="effectKey"):
    """Cache entries that apply currentCard's eff_<key>_* deltas to `player`,
    clamped to 0..MAX_TOKENS. Leaves old_<r> / new_<r> for the hand swap and
    `effectLabel` for the notification."""
    entries = [save("old_" + r, lookup(RES_VAR[r], player, START_TOKENS)) for r in RESOURCES]
    for r in RESOURCES:
        delta = lookup("currentCard", fmt("eff_($1)_%s" % r, C(key_var)), 0)
        new = S("maxValue", list=S("createList", arg1=0, arg2=S(
            "minValue", list=S("createList", arg1=MAX_TOKENS, arg2=S(
                "add", arg1=C("old_" + r), arg2=delta)))))
        entries.append(save("new_" + r, new))
        entries.append(save(RES_VAR[r], set_field(RES_VAR[r], player, C("new_" + r))))
    entries.append(save("effectLabel",
                        lookup("currentCard", fmt("eff_($1)_label", C(key_var)),
                               T("noChange", "No change"))))
    return entries


def swap_hand_cards(player):
    """Replace the card of every resource that just changed: the old value's
    card goes back to its pool, the new value's card is dealt. Both actions
    skip when the value did not move, so an unaffected card never flickers."""
    acts = []
    for r in RESOURCES:
        unchanged = [EQ(C("old_" + r), C("new_" + r))]
        acts += [
            A("recallCards", skipCondition=unchanged,
              deck=pool_deck(r, C("old_" + r)), type=r, targets=one(player)),
            A("dealDeck", skipCondition=unchanged,
              deck=pool_deck(r, C("new_" + r)), qnt=1, sortBy="weight", order="asc",
              targets=one(player)),
        ]
    return acts


def deal_starting_hand(targets):
    """Four cards at START_TOKENS. `targets` may be one id (wrapped) or a list."""
    return [A("dealDeck", deck="pool_%s_%d" % (r, START_TOKENS), qnt=1,
              sortBy="weight", order="asc", targets=targets) for r in RESOURCES]


def return_hand(player):
    """Send a departing player's four cards back to the pools they came from."""
    return [A("recallCards", deck=pool_deck(r, lookup(RES_VAR[r], player, START_TOKENS)),
              type=r, targets=one(player)) for r in RESOURCES]


def set_score(player, value):
    return A("updateScore", scores=one(S("createDict", keys=["list", "score"],
                                         values=S("createList", arg1=one(player), arg2=value))))


def recompute_players():
    return [
        save("players", S("allPlayers")),
        save("numPlayers", LEN(S("allPlayers"))),
        save("turnsPerRound", S("multiply", arg1=C("numPlayers"),
                                arg2=TURNS_PER_PLAYER_PER_ROUND)),
    ]


# ----------------------------------------------------------------- the turn
def option_board(actors, duration, saveValueInCache, highlight,
                 neededVotes=None, defaultSelect=None):
    """The whole choosing moment: the options as cards on a board that exists
    only for as long as the choice takes.

    Last turn's cards go out, one card per option comes in, a widget is built
    from just this card's option decks, the actors click, and the board is
    taken away again. Both kinds of choice run through here — the drawer alone
    on a Decision or Coin Toss card (one actor, `defaultSelect` covering a
    drawer who never clicks), and the whole table at once on an Everyone card
    (`neededVotes` actors, no defaultSelect: a silent player takes no
    consequence, which the effect lookup handles by finding no entry).

    Once the clicking is done the chosen deck — or decks, when the whole table
    chose — is highlighted and held for three seconds, so everyone sees what
    was picked before the board disappears.

    The reminder chime plays to whoever has to decide and nobody else."""
    # The prompt here is the card's own words. Which card type it is and whose
    # turn it is are said on the Continue votes; repeating them over the board
    # is noise when the options are already in front of you.
    choice = dict(actors=actors, decks=C("optDecks"),
                  question=C("currentText"), duration=duration)
    if neededVotes is not None:
        choice.update(terminationCondition="get_needed_votes", neededVotes=neededVotes)
    if defaultSelect is not None:
        choice["defaultSelect"] = defaultSelect
    return option_cards() + [
        # The board is built around this card's options and nothing else, so a
        # two-option card gets two decks and a three-option card gets three.
        # dimensions is [rows, columns]: two options stack one per row, and a
        # third goes into a 2x2 rather than a third very short row.
        A("createGenericCardWidget", decks=C("optDecks"),
          dimensions=IF(S("greaterThan", arg1=C("numOptions"), arg2=2),
                        [2, 2], S("createList", arg1=C("numOptions"), arg2=1)),
          ratio=str(CARD_RATIO), cardback="cardback", backgroundImage=WOOD,
          enlargeOnHover=True),
        A("selectCentralWidgetDeck", **choice,
          **{"sounds.list": ["soundboard.reminder"], "playList.0": actors},
          saveValueInCache=saveValueInCache),
        # Show what was chosen, and hold it there long enough to register.
        A("highlightDecks", decks=highlight, color=CHOSEN_COLOUR),
        A("emptyAction", delay=CHOSEN_SECONDS),
        A("removeAllHighlightDecks"),
        # The choice is made, so the board has nothing left to show: take it
        # away and the table is back to four hands and a conversation.
        A("removeWidget", id="GenericCardWidget"),
    ]


def continue_vote(title, question, skipCondition=None):
    """A card's words put on screen as a one-option poll rather than a timed
    notification.

    A notification sits there for its full duration whether the table has read
    it or not; this waits for the person running the game. The host is the only
    actor and there is NO duration: a moderator reads the card out, talks it
    through with the table for as long as that takes, and clicks Continue when
    the group is ready. Vote questions render HTML as literal tags, so
    everything shown here is plain text."""
    return A("createVote", skipCondition=skipCondition,
             title=title, type="target_poll",
             terminationCondition="get_all_votes", showResultInRealTime=False,
             showResultDuration=1, showResultDelay=0, oneClick=True, vertical=True,
             actors=C("host"), question=question, image=C("cardImage"),
             targets=T("continueTargets", ["Continue"]),
             pollVoteTargetsOptions=T("continueOptions", {
                 "Continue": {"icon": ICON + "like.svg", "backgroundColor": "#D3D3D3",
                              "boxIconColor": "#D3D3D3", "textColor": "black",
                              "widgetIconColor": "green"},
             }),
             **{"sounds.list": ["soundboard.reminder"], "playList.0": C("host")})


def option_cards():
    """One face-up card per option of the current card, in the deck the drawer
    clicks to choose it.

    Last turn's cards are pushed to a discard first: the engine has no action
    that deletes a card, and a leftover card would sit under the new one and
    still be clickable. The third card is only created when the card has three
    options — an empty opt_c is simply left out of the widget."""
    acts = [A("moveCards", type="deck", from_=OPT_DECKS, to=OPT_DISCARD)]
    for i, (deck, letter) in enumerate(zip(OPT_DECKS, OPT_LETTERS)):
        acts.append(A(
            "createCard",
            skipCondition=None if i < 2 else [S("lessThan", arg1=C("numOptions"), arg2=3)],
            deck=deck,
            # Unique per turn, so a card never collides with one in the discard.
            name=fmt("%s_($1)_($2)" % deck, C("gameLoopIndex"), C("loopIndex")),
            cardText=C("opt" + letter),
            fontHeightPercentage=OPT_FONT_PERCENT, ratio=CARD_RATIO,
            background=OPT_BG[i], textColor="#000000"))
    return acts


def keep_playing_vote():
    """The host's end-of-round call: keep playing (scores stay) or end the game.

    Deliberately NOT the Emeralds three-way vote — this game has no scores to
    reset, so "Keep playing" / "End Game" is the whole choice. The validator
    only holds a vote to the Emeralds template when it saves `reset`, which
    this one does not. A silent host keeps the game going, as in Emeralds.
    """
    return A("createVote",
             title=T("keepPlayingTitle", "Keep playing?"), type="target_poll",
             terminationCondition="get_majority", showResultInRealTime=True,
             showResultDuration=1, showResultDelay=0, duration=120,
             allowRevoting=True, oneClick=True, vertical=True,
             question=T("keepPlayingQuestion", "Would you like to play another round?"),
             targets=T("keepPlayingTargets", ["Keep playing", "End Game"]),
             pollVoteTargetsOptions=T("keepPlayingOptions", {
                 "Keep playing": {"icon": ICON + "like.svg", "backgroundColor": "#D3D3D3",
                                  "boxIconColor": "#D3D3D3", "textColor": "black",
                                  "widgetIconColor": "green"},
                 "End Game": {"icon": ICON + "dislike.svg", "backgroundColor": "#D3D3D3",
                              "boxIconColor": "#D3D3D3", "textColor": "black",
                              "widgetIconColor": "red"},
             }),
             actors=C("host"),
             **{"sounds.list": ["soundboard.reminder"], "playList.0": C("host")},
             saveValueInCache=[
                 # Compared against the hoisted list, never a second literal copy.
                 save("playAgain", NOT(S("isTargetGotMajority",
                                         voteResult=C("lastActionResult"),
                                         target=C("keepPlayingTargets.1")))),
             ])


def build_turn_loop():
    cur = C("currentPlayer")
    is_choice = OR(EQ(C("currentType"), "decision"), EQ(C("currentType"), "coin"))
    is_everyone = EQ(C("currentType"), "everyone")
    is_chance = EQ(C("currentType"), "chance")

    draw = G("Draw a card", [
        A("emptyAction", saveValueInCache=[
            save("currentPlayer", AT(C("players"), S("remainder",
                 arg1=S("add", arg1=C("loopIndex"), arg2=C("gameLoopIndex")),
                 arg2=C("numPlayers")))),
            # Out of cards? Reshuffle the whole deck and start over.
            save("needShuffle", S("greaterThanOrEqual", arg1=C("drawIndex"),
                                  arg2=LEN(C("deckCards")))),
            save("deckCards", IF(C("needShuffle"),
                                 S("shuffleList", list=S("getDeckCards", deck="cards")),
                                 C("deckCards"))),
            save("drawIndex", IF(C("needShuffle"), 0, C("drawIndex"))),
            save("currentCard", AT(C("deckCards"), C("drawIndex"))),
            save("drawIndex", S("inc", arg=C("drawIndex"))),
            save("currentType", field(C("currentCard"), "type")),
            save("currentText", field(C("currentCard"), "text")),
            save("cardDuration", field(C("currentCard"), "duration")),
            save("numOptions", field(C("currentCard"), "numOptions")),
            save("optA", field(C("currentCard"), "optA")),
            save("optB", field(C("currentCard"), "optB")),
            save("optC", field(C("currentCard"), "optC")),
            save("coinOption", field(C("currentCard"), "coinOption")),
            # The decks this card's options live in — two or three of them.
            # The widget is built from this list, the drawer clicks one of
            # them, and a timed-out drawer gets a random one of them.
            save("optDecks", S("sublist", list=S("createList", arg1=OPT_DECKS[0],
                                                 arg2=OPT_DECKS[1], arg3=OPT_DECKS[2]),
                               start=0, end=C("numOptions"))),
            save("typeLabel", lookup("typeLabels", C("currentType"), T("cardFallback", "Card"))),
            # Every prompt opens by saying what kind of card this is and whose
            # it is — "DECISION FOR ANKIT", or just "EVERYONE" when it is the
            # whole table's. A vote or SCWD title is easy to miss, so this
            # rides in the question, which nobody can miss.
            save("promptPrefix", IF(is_everyone,
                                    T("everyonePrefix", "EVERYONE"),
                                    tfmt("fmtPromptPrefix", "($1) FOR ($2)",
                                         lookup("typeLabelsUpper", C("currentType"),
                                                T("cardFallbackUpper", "CARD")),
                                         S("toUpperCase", text=name_of(cur))))),
            save("cardPrompt", tfmt("fmtPrompt", "($1): ($2)",
                                    C("promptPrefix"), C("currentText"))),
            # A picture per kind of card, so the Continue vote says what it is
            # before anybody reads a word of it.
            save("cardImage", lookup("typeImages", C("currentType"),
                                     C("typeImages.decision"))),
            # Defaults for the no-choice path (Chance); the Decide group overrides.
            save("effectKey", "A"),
            save("outcomeText", getc("currentText")),
            save("isCoinFlip", False),
        ]),
        A("highlightPlayers", color="red", listOfPlayers=one(cur)),
        # The reading-aloud moment: the drawer reads the situation to the table
        # and everyone clicks Continue when they have taken it in, with the old
        # notification's timer as the ceiling. Chance cards get theirs with the
        # consequence instead.
        continue_vote(
            title=IF(is_everyone,
                     T("everyoneCardHeader", "Everyone card – everybody decides!"),
                     tfmt("fmtDrewCard", "($1) drew a ($2) card",
                          name_of(cur), C("typeLabel"))),
            question=C("cardPrompt"), skipCondition=[is_chance]),
    ])

    decide = G("Drawer decides", skipCondition=[NOT(is_choice)],
               actions=option_board(
        # The drawer clicks — not the host, who only owns Continue.
        actors=one(cur), duration=timed(cur, C("cardDuration")),
        highlight=one(C("chosenDeck")),
        # The drawer never clicked: the engine picks one for them, which is
        # what the vote's randomSelectForOneAnswerTargetVote postHandler did.
        defaultSelect=S("randomElement", list=C("optDecks")),
        saveValueInCache=[
            # Result is {userId: deckId}; the default covers a drawer who left
            # between the deal and the click.
            save("chosenDeck", lookup("lastActionResult", cur, C("optDecks.0"))),
            save("chosenKey", IF(EQ(C("chosenDeck"), OPT_DECKS[0]), "A",
                                 IF(EQ(C("chosenDeck"), OPT_DECKS[1]), "B", "C"))),
            save("chosenText", lookup("currentCard",
                                      fmt("opt($1)", C("chosenKey")), C("optA"))),
            save("isCoinFlip", AND(EQ(C("currentType"), "coin"),
                                   EQ(C("chosenKey"), C("coinOption")))),
            save("effectKey", IF(C("isCoinFlip"),
                                 S("randomElement", list=["H", "T"]),
                                 C("chosenKey"))),
            save("flipText", IF(EQ(C("effectKey"), "H"),
                                field(C("currentCard"), "headsText"),
                                field(C("currentCard"), "tailsText"))),
            # A flip says how it landed and what happened, and nothing else:
            # the option they gambled on is already behind them, and the
            # Continue vote's prefix says whose toss it was. (Plain text — a
            # vote question renders HTML as literal tags.)
            save("outcomeText", IF(C("isCoinFlip"),
                                   tfmt("fmtCoinOutcome", "($1) ($2)",
                                        IF(EQ(C("effectKey"), "H"),
                                           T("heads", "Heads!"), T("tails", "Tails!")),
                                        C("flipText")),
                                   C("chosenText"))),
        ]))

    apply_one = G("Apply to the drawer", skipCondition=[is_everyone], actions=[
        A("emptyAction", saveValueInCache=apply_effect(cur) + [
            # A Chance card never stated its price, and neither did a coin
            # flip's result — so spell it out. A chosen option already carries
            # its price in its own text, so it is left alone.
            save("outcomePrompt", tfmt(
                "fmtPrompt", "($1): ($2)", C("promptPrefix"),
                IF(OR(is_chance, C("isCoinFlip")),
                   tfmt("fmtOutcomeCost", "($1) ($2)",
                        C("outcomeText"), C("effectLabel")),
                   C("outcomeText")))),
        ]),
    ] + swap_hand_cards(cur) + [
        set_score(cur, total_for(cur)),
        # For a Chance card this IS the read-aloud moment — the situation was
        # not shown before, and the host holds the table here as long as it needs.
        continue_vote(
            title=tfmt("fmtConsequence", "($1): ($2)", name_of(cur), C("effectLabel")),
            question=C("outcomePrompt")),
    ])

    everyone_vote = G("Everyone decides", skipCondition=[NOT(is_everyone)],
                      actions=option_board(
        actors=C("players"), duration=C("cardDuration"),
        # Everyone clicks their own option on the same board; the action ends
        # when the last player has, or when the card's timer runs out.
        neededVotes=C("numPlayers"),
        # Every option somebody chose lights up, each one only once.
        highlight=S("unique", list=S("getObjectValues", obj=C("everyoneChoices"))),
        saveValueInCache=[
            # {userId: deckId} — one entry per player who clicked, which is
            # what the vote's answersVoters used to give us, keyed the other
            # way round. The per-option lists are filled in as the effects are
            # applied, so they start empty here.
            save("everyoneChoices", getc("lastActionResult")),
            save("votersA", []),
            save("votersB", []),
            save("votersC", []),
        ]))

    ep = C("everyonePlayer")
    everyone_apply = G("Apply to everyone", skipCondition=[NOT(is_everyone)],
                       repeat={"qnt": getc("numPlayers")}, actions=[
        A("emptyAction", saveValueInCache=[
            save("everyonePlayer", AT(C("players"), C("repeatIndex"))),
            # A player who never clicked has no entry, so they land on "X",
            # which matches no eff_ field and costs them nothing.
            save("everyoneDeck", lookup("everyoneChoices", ep, "none")),
            save("effectKey", IF(EQ(C("everyoneDeck"), OPT_DECKS[0]), "A",
                                 IF(EQ(C("everyoneDeck"), OPT_DECKS[1]), "B",
                                    IF(EQ(C("everyoneDeck"), OPT_DECKS[2]), "C", "X")))),
            # Collect who chose what on the way past, for the summary below.
            save("votersA", IF(EQ(C("effectKey"), "A"),
                               S("append", list=C("votersA"), element=ep), C("votersA"))),
            save("votersB", IF(EQ(C("effectKey"), "B"),
                               S("append", list=C("votersB"), element=ep), C("votersB"))),
            save("votersC", IF(EQ(C("effectKey"), "C"),
                               S("append", list=C("votersC"), element=ep), C("votersC"))),
        ] + apply_effect(ep)),
    ] + swap_hand_cards(ep) + [set_score(ep, total_for(ep))])

    def who(voters):
        return IF(EQ(LEN(voters), 0), T("nobody", "nobody"), names(voters))

    def line(letter, voters):
        # The letter is an identifier, not copy; the template around it is.
        return tfmt("fmtChoiceLine", "<b>($1)</b> (($2)): ($3)", letter,
                    lookup("currentCard", "eff_%s_label" % letter, C("noChange")), who(voters))

    everyone_summary = G("Everyone's choices", skipCondition=[NOT(is_everyone)], actions=[
        A("createNotification", duration=10, to=C("players"),
          header=T("everyonesChoicesHeader", "Everyone's choices"),
          text=IF(EQ(C("numOptions"), 3),
                  tfmt("fmtThreeLines", "($1)<br/>($2)<br/>($3)", line("A", C("votersA")),
                       line("B", C("votersB")), line("C", C("votersC"))),
                  tfmt("fmtTwoLines", "($1)<br/>($2)", line("A", C("votersA")),
                       line("B", C("votersB"))))),
    ])

    next_turn = G("Next turn", [
        A("removeAllHighlights"),
        A("emptyAction", saveValueInCache=[
            save("isActionLoop", S("lessThan", arg1=C("loopIndex"),
                                   arg2=S("dec", arg=C("turnsPerRound")))),
        ]),
    ])

    return [draw, decide, apply_one, everyone_vote, everyone_apply, everyone_summary,
            next_turn]


# ---------------------------------------------------------------- the game
def build_game():
    before = [
        A("changeBackground", image=T("wallpaperImg", "wallpaper")),
        A("emptyAction", saveValueInCache=recompute_players() + [
            save("host", HOST_VALUE),
            save("drawIndex", 0),
            save("deckCards", []),
            # contains() on an unwritten var throws, and logicalAND does not
            # short-circuit — so these exist before the first Everyone card.
            save("votersA", []),
            save("votersB", []),
            save("votersC", []),
            save("playAgain", True),
        ] + fresh_resources()),
        welcome(),
        tutorial_vote(),
        # createDeck IMPORTS the deck-store script. 'cards' holds the situation
        # cards and is only ever read; the sixteen pools each hold one resource
        # card's copies and are what hands are dealt from and recalled to.
        A("createDeck", name=DECK_NAME, customName="cards", set="all", public=False),
    ] + [A("createDeck", name=DECK_NAME, customName="pool_%s_%d" % (r, v),
           set="%s_%d" % (r, v), public=False)
         for r in RESOURCES for v in range(MAX_TOKENS + 1)] + [
        # The option decks are public because the drawer has to click them, and
        # they carry no counter: one card each is the whole point.
    ] + [A("createCustomDeck", name=deck, public=True, counter=False, label=letter)
         for deck, letter in zip(OPT_DECKS, OPT_LETTERS)] + [
        # Where a turn's option cards go when the next turn builds its own.
        A("createCustomDeck", name=OPT_DISCARD, public=False, counter=False),
        A("emptyAction", saveValueInCache=[
            save("deckCards", S("shuffleList", list=S("getDeckCards", deck="cards"))),
        ]),
        A("changeLayout", type="HIGHLIGHT", direction="VERTICAL", percent=35),
        # Room for the hand below the cameras. The resource cards are landscape
        # now, so a short row holds them without increaseHandHeight.
        A("setImagesRow", maxHeight=140, images=["transparent"]),
    ] + deal_starting_hand(C("players")) + [
        # The hands ARE the board: open every hand, and let players (and
        # spectators) look at each other's.
        A("showAllPlayersHands"),
        A("showHand", from_=C("players"), to=C("players")),
        A("showHand", from_=C("players"), to="spectators"),
        A("showScore", order="highest", from_=C("players"), to=C("players")),
        A("updateScore", scores=one(S("createDict", keys=["list", "score"],
                                      values=S("createList", arg1=C("players"),
                                               arg2=START_TOKENS * len(RESOURCES))))),
    ]

    loop = []
    loop.append(G("Tutorial", skipCondition=[NOT(C("tutorial"))], actions=[
        A("createNotification",
          header=T("howToPlay1Header", "%s – 1 of 2: your resources" % GAME), duration=14,
          to=C("learners"),
          text=T("howToPlay1Text", "You are a parent doing your best on not enough. You hold four "
               "resources – <b>Time/Energy</b>, <b>Home/Family</b>, "
               "<b>Money/Debt</b> and <b>Work/Job</b> – and you start with "
               "<b>3 of each</b>. The four cards in your hand show yours, and "
               "everyone's hand is open, so you can see each other's."
               "<br/><br/>Cards will cost you a point of one of them, and "
               "now and then give one back. Nothing goes below 0 or above 3. The "
               "number in your camera is your four added together.")),
        A("createNotification",
          header=T("howToPlay2Header", "%s – 2 of 2: the cards" % GAME), duration=16,
          to=C("learners"),
          text=T("howToPlay2Text", "On your turn you draw a card and the group reads it out. Every "
               "option shows its price before you choose."
               "<br/><br/><b>Decision</b> – the options appear as cards in the "
               "middle of the table, and you click the one you choose and pay "
               "its price.<br/><b>Coin Toss</b> – one option is a gamble: "
               "heads and tails cost different things.<br/><b>Chance</b> – "
               "something just happens to you.<br/><b>Everyone</b> – every "
               "player answers for themselves at the same time.<br/><br/>Take "
               "your time and talk it through – that is the point.")),
        A("emptyAction", saveValueInCache=[save("tutorial", False)]),
    ]))

    loop.append(build_turn_loop())

    loop.append(G("Round over", [
        A("createNotification", duration=8, to=C("players"),
          header=T("roundOverHeader", "Round over"),
          text=tfmt("fmtRoundOver", "Take a look at everyone's cards. Then <b>($1)</b> decides "
                    "whether to keep going.", names(C("host")))),
    ]))

    loop.append(G("Keep playing?", [keep_playing_vote()], checkWinCondition=True))
    loop.append(G("Change players", [
        A("emptyAction", saveValueInCache=recompute_players()),
    ], turnSpectatorsToPlayers=True, turnPlayersToSpectators=True))

    spectator_to_player = [
        A("emptyAction", saveValueInCache=[save("newPlayer", getc("waitingSpectator"))]
          + recompute_players() + [
        ] + [save(RES_VAR[r], set_field(RES_VAR[r], C("newPlayer"), START_TOKENS))
             for r in RESOURCES]),
        A("setRole", roleId="player", playerId=C("newPlayer")),
        A("updateScore", scores=one(S("createDict", keys=["list", "score"],
                                      values=S("createList", arg1=one(C("newPlayer")),
                                               arg2=START_TOKENS * len(RESOURCES))))),
        A("showScore", order="highest", from_=C("players"), to=C("players")),
    ] + deal_starting_hand(one(C("newPlayer"))) + [
        A("showAllPlayersHands"),
        A("showHand", from_=C("players"), to=C("players")),
        A("showHand", from_=C("players"), to="spectators"),
        A("changeLayout", type="HIGHLIGHT", direction="VERTICAL", percent=35),
    ]
    # The leaver's cards go back to their pools so the copies stay in circulation.
    player_to_spectator = return_hand(C("oldPlayer")) + [
        A("emptyAction", saveValueInCache=recompute_players()),
        A("showHand", from_=C("players"), to=C("players")),
        A("showHand", from_=C("players"), to="spectators"),
        A("changeLayout", type="HIGHLIGHT", direction="VERTICAL", percent=35),
    ]

    post_game = [
        A("removeAllHighlights"),
        A("createNotification", duration=12, image=C("bannerImg"), to=C("players"),
          header=T("gameOverHeader", "That's %s." % GAME),
          text=T("gameOverText", "There is no winner here. Take a look at where everyone "
                 "ended up, and talk about which choices were hardest – and which ones "
                 "were not really choices at all.")),
    ]

    # Display maps read by name at runtime, so they are strings too.
    T("typeLabels", TYPE_LABEL)
    T("typeLabelsUpper", {k: v.upper() for k, v in TYPE_LABEL.items()})
    # Public-domain paintings, one per card type — see scripts/gettin_by/make_art.py.
    T("typeImages", {k: IMAGES.get("type_" + k, TRANSPARENT) for k in TYPE_LABEL})
    init = build_init()
    init["strings"] = {"Default": dict(sorted(STRINGS.items()))}
    return {
        "gameInitOptions": init,
        "visualSettings": {
            "backgroundColor": BG,
            "textColor": TEXT,
            "borderColor": BORDER,
            # Four landscape cards, never played, on the standard wood strip.
            "cardHandBackgroundImage": WOOD,
        },
        "beforeLoopActions": before,
        "gameLoop": loop,
        "turnSpectatorToPlayerActions": spectator_to_player,
        "turnPlayerToSpectatorActions": player_to_spectator,
        "postGameActions": post_game,
        # An activity, not a contest: everybody at the table is a "winner" so
        # the engine has something to show, and the host vote is the only exit.
        "playersWinCondition": {
            "winners": S("getPlayerNamesByIds", ids=C("players")),
            "gameOverCondition": NOT(C("playAgain")),
        },
        "winnersInfo": {"userIds": S("getCachedValue", name="players")},
    }


def build_init():
    return {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": True,
        "allowPlayerBecomeSpectator": True,
        "roleConfirmation": False,
        "useDefaultRoles": True,
        "minPlayers": MIN_PLAYERS,
        "maxPlayers": MAX_PLAYERS,
        "timePerRound": 12,
        "teams": {
            "all": {
                "id": "all", "name": "All",
                "description": "Parents doing their best on not enough.",
                "color": BORDER,
                "roles": ["player"],
            },
        },
        "roles": [{
            "roleInfo": {
                "id": "player", "name": "Player",
                "description": "Three of everything, and a stack of hard choices.",
                "avatar": AVATAR, "team": "all", "prefix": "a ",
            },
            "isDefaultRole": True, "isRequired": False,
        }],
        "rolesPreset": {},
        "images": {
            "transparent": {"url": TRANSPARENT},
            "cardback": {"url": CARDBACK},
            "wallpaper": {"url": IMAGES.get("wallpaper", TRANSPARENT)},
            "banner": {"url": IMAGES.get("banner", TRANSPARENT)},
        },
        "soundboard": {
            "default": {
                "reminder": "https://res.cloudinary.com/liars-club/video/upload/audio/reminder.mp4",
            },
        },
    }


# --------------------------------------------------------------- rulebook
def build_describe():
    return {
        "name": GAME,
        "demo": False,
        "parallel": False,
        "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",
        "banner": IMAGES.get("banner", TRANSPARENT),
        "description": {
            "summary": "Walk a mile in the shoes of a parent getting by on not enough. "
                       "Draw a card, make the hard call, and watch what it costs.",
            "description_title": "%s Overview" % GAME,
            "# Players": "%d-%d" % (MIN_PLAYERS, MAX_PLAYERS),
            "players": "%d-%d" % (MIN_PLAYERS, MAX_PLAYERS),
            "Duration": "12 mins/round",
        },
        "rules": [
            {"name": "Basic Rules", "icon": "icon.png", "content": [
                {"title": "Your resources",
                 "text": "Every player holds four resources: Time/Energy, Home/Family, "
                         "Money/Debt and Work/Job. You start with 3 of each, shown on the "
                         "board. Resources never go below 0 or above 3."},
                {"title": "Your turn",
                 "text": "Draw a card and read it aloud. Decision cards give you two or "
                         "three options, which appear as cards in the middle of the "
                         "table; click the one you choose and pay its price. Coin Toss cards "
                         "include an option that is a gamble – heads and tails cost "
                         "different things. Chance cards just happen to you."},
                {"title": "Everyone cards",
                 "text": "When an Everyone card comes up, every player at the table "
                         "chooses for themselves at the same time, and each pays for "
                         "their own choice."},
            ]},
            {"name": "Win Conditions", "icon": "icon.png", "content": [
                {"title": "Nobody wins",
                 "text": "This is an activity, not a contest. After everyone has had two "
                         "turns, the host decides whether to keep playing or end the game. "
                         "When you stop, look at everyone's cards and talk about the choices."},
            ]},
        ],
        "tags": ["party game", "discussion", "educational"],
    }


def main():
    game = build_game()
    # No in-game tutorials since 2026-11-26 (Quick Rules replace them): strip the one this builder makes.
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '../remove_tutorials'))
    from remove_tutorials import strip_tutorial
    game = strip_tutorial(game)
    describe = build_describe()
    for fname, obj in (("gettin_by.json", game), ("gettin_by_describe.json", describe)):
        path = os.path.join(GJ, fname)
        with open(path, "w") as f:
            json.dump(obj, f, indent=1)
            f.write("\n")
        print("wrote %-28s %7d bytes" % (fname, os.path.getsize(path)))


if __name__ == "__main__":
    main()
