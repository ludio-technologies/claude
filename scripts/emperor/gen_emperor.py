#!/usr/bin/env python3
"""Build Emperor — deck, game JSON and rulebook.

  python3 scripts/emperor/gen_emperor.py

Writes game_jsons/emperor_cards.json, emperor.json and
emperor_describe.json. This script is the source of truth: the JSON under
game_jsons/ is generated, so change the rules here and re-run, never by hand.

Card art comes from scripts/emperor/emperor_images.json — run
gen_emperor_images.py first if that file is missing.

WHY A PREHANDLER GAME
---------------------
Emperor's play rule ("same number of cards as the lead, all one rank, lower than
the lead, Jesters wild") cannot be expressed with playCards' minCards/maxCards
alone, and rejecting a bad play after the cards have already left the hand is not
recoverable. preHandler runs BEFORE the cards move and hands the player back an
error, so the rule can live in the action that enforces it.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GJ = os.path.join(ROOT, "game_jsons")
IMAGES = json.load(open(os.path.join(HERE, "emperor_images.json")))

TITLES = {
    1: "Emperor", 2: "Archbishop", 3: "Earl Marshal", 4: "Baroness",
    5: "Abbess", 6: "Knight", 7: "Seamstress", 8: "Mason", 9: "Cook",
    10: "Shepherdess", 11: "Stonecutter", 12: "Peasant", 13: "Jester",
}
JESTER_RANK = 13
PASS_CARD = "pass"
PASS_RANK = 99          # never comparable to a real rank; matched by name only
PASS_POOL = 24          # recycled, so one per player per turn is plenty
MAX_PLAY = 14           # twelve 12s plus both Jesters — the largest legal play
TAX_PICK = "tax_pick"   # scratch deck the automated tax pulls one rank through
DECK_NAME = "emperor_cards"
DECK_SIZE = 80          # 78 numbered (rank N appears N times) + 2 Jesters
NO_LEAD_RANK = 14       # sentinel: beats nothing, everything beats it
AI_MODEL = "deepseek/deepseek-v4-pro-0813"     # the 2026-batch default (scripts/review_bots.py)
AI_VISION_MODEL = "xiaomi/mimo-v2.6-pro"

# Smart bots (Ankit 2026-10-01: random selections cannot build a multi-card play).
# Facts + decision criterion only; the hand, the prompt and the preHandler's error on a
# rejected pick (up to 3 retries) are sent by the engine.
AI_RULES = ("Emperor is a climbing card game. Cards are ranks 1 to 12, labelled '<rank> <title>'; LOWER "
            "numbers are BETTER (1 Emperor is the best) and rank N has N copies. The two Jesters are wild. "
            "The goal is to empty your hand first. A play is any number of cards that are all ONE rank; "
            "Jesters may join any set as that rank. To beat the table you must play EXACTLY as many cards as "
            "the lead, of a LOWER rank number. Instead of beating it you may play your Pass card on its own "
            "to sit this turn out; you can come back in later in the same trick.")
AI_LEAD_GOAL = ("You lead. Play ALL your copies of your WORST rank (the highest number you hold) together, "
                "without Jesters - dump the bad cards and keep low numbers and Jesters for later. If your whole "
                "hand is one rank plus Jesters, play it all. Never play the Pass card when leading. "
                "Decide quickly: do not list options.")
AI_FOLLOW_FMT = ("The lead is ($1) card(s) of rank ($2). Either play EXACTLY ($1) cards that are all one rank "
                 "LOWER than ($2) - choose the HIGHEST-numbered rank that does it, so you keep your best cards, "
                 "and add Jesters only to complete the count - or play only your Pass card. Pass when beating it "
                 "would cost you a 1, 2 or 3 or a Jester and you still hold many cards. "
                 "Decide quickly: do not list options.")
AI_TAX_GOAL = ("Taxes: you must send cards back down to the player below you. Send your WORST cards - the "
               "highest rank numbers in your hand. Never send a Jester or a low number.")
MIN_PLAYERS, MAX_PLAYERS = 3, 8

# The table: one pile per player plus the spent pile (Ankit 2026-10-01: a single lead
# pile made it hard to see who played what). Your plays stack on your own pile and stay
# there - inspectable - until the trick ends, when every pile moves to "spent".
SEATS = ["seat_%d" % i for i in range(MAX_PLAYERS)]
SPACERS = ["gap_0", "gap_1"]


def table_dims(n):
    """[rows, cols] for n seat piles: one row up to five, then two."""
    return [1, n] if n <= 5 else [2, -(-n // 2)]


def table_gaps(n):
    rows, cols = table_dims(n)
    return SPACERS[:rows * cols - n]


TABLE_DIMS = {str(n): table_dims(n) for n in range(MIN_PLAYERS, MAX_PLAYERS + 1)}
TABLE_GAPS = {str(n): table_gaps(n) for n in range(MIN_PLAYERS, MAX_PLAYERS + 1)}
LEAD_GOLD = "#C9A227"

BG, BORDER, TEXT = "#2B1B4A", "#C9A227", "white"
CRIMSON = "#9E2B2B"   # the count badge on a card pile
WOOD = "https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg"
TRANSPARENT = "https://res.cloudinary.com/liars-club/image/upload/transparent_sbx4wv.png"
WINNER_GIF = "https://res.cloudinary.com/liars-club/image/upload/winner_h5eyfr.gif"
AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"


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

    A trailing underscore is stripped, so `from_` reaches the engine as the
    payload field `from` without colliding with the Python keyword.
    """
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


def A(key, skipCondition=None, postHandler=None, saveValueInCache=None,
      preHandler=None, **payload):
    """An action. Field order matches the repo's canonical ACTION_FIELD_ORDER."""
    act = {"key": key}
    if skipCondition is not None:
        act["skipCondition"] = _norm_skip(skipCondition)
    if payload:
        act["payload"] = _split(payload)
    if preHandler is not None:
        act["preHandler"] = preHandler
    if postHandler is not None:
        act["postHandler"] = postHandler
    if saveValueInCache is not None:
        act["saveValueInCache"] = saveValueInCache
    return act


def G(name, actions, skipCondition=None, repeat=None, parallel=None,
      checkWinCondition=None, **flags):
    g = {"name": name}
    for k in ("turnPlayersToSpectators", "turnSpectatorsToPlayers"):
        if k in flags:
            g[k] = flags[k]
    if skipCondition is not None:
        g["skipCondition"] = _norm_skip(skipCondition)
    if repeat is not None:
        g["repeat"] = repeat
    if parallel is not None:
        g["parallel"] = parallel
    if checkWinCondition is not None:
        g["checkWinCondition"] = checkWinCondition
    g["actions"] = actions
    return g


def save(name, value):
    """One saveValueInCache entry.

    The value must be a literal or a selector — a bare cached reference is NOT
    valid here and does not fail loudly: the engine stores the reference as a
    literal string, so the var ends up holding the seven characters "order.0"
    instead of a player id, and the next lookup dies somewhere else entirely
    with "Cannot read properties of undefined". Refuse it at build time.
    """
    if isinstance(value, Cached):
        raise ValueError(
            "save(%r, C(%r)): a saveValueInCache value cannot be a bare cached "
            "reference. Use getc(%r) to copy the var, or AT(C('list'), i) to "
            "index into it." % (name, str(value), str(value)))
    return {"name": name, "value": value}


def getc(name):
    """Read a cache var where a bare `cached` reference is not accepted.

    Only three places need this: the top-level `value` of a saveValueInCache
    entry, a skipCondition entry, and a repeat/parallel `qnt`. Everywhere else —
    payload fields and selector params — use C(name), which the engine reads
    directly and which does not pay for a wrapper selector.
    """
    return S("getCachedValue", name=name)


def _norm_skip(condition):
    """A skipCondition is a LIST of selector objects — a bare cached reference
    is not one, so a boolean flag has to be read through getCachedValue here.
    Normalising centrally means no call site can forget."""
    entries = condition if isinstance(condition, list) else [condition]
    return [getc(str(e)) if isinstance(e, Cached) else e for e in entries]


# Shorthands for the selectors this game leans on hardest.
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


def WITHOUT(lst, element):
    """listsSubtract drops every occurrence of every element in list2."""
    return S("listsSubtract", list1=lst, list2=S("createList", arg1=element))


def fmt(template, *args):
    kw = {"format": template}
    for i, a in enumerate(args):
        kw["arg%d" % (i + 1)] = a
    return S("formatString", **kw)


def names(ids):
    return S("listToString", list=S("getPlayerNamesByIds", ids=ids))


def name_of(pid):
    return S("getPlayerNameById", id=pid)


# Every card face also gets an image ALIAS, so notifications can show the cards
# they are describing. A notification's `images` list takes aliases, not URLs,
# and aliases are string literals — they go in preset, never cached.
CARD_IMAGE_ALIASES = dict(
    [("card_%d" % r, {"url": IMAGES["r%d" % r]["url"]}) for r in range(1, 13)]
    + [("card_jester", {"url": IMAGES["jester"]["url"]}),
       ("card_pass", {"url": IMAGES["pass"]["url"]})])

# Taking a trick plays an animation on the winner's camera, chosen by the rank
# they won with — so the table sees WHICH card took it, not just that someone
# did. Keyed by rank as a string, the same shape Climb the Ladder uses.
#
# All thirteen were picked on LottieFiles for the cute, minimalist look and
# pulled through the handoff flow: save to workspace -> enable asset CDN ->
# set Asset link format to Optimized Lottie JSON. That last step matters —
# the CDN only serves the format you select, and the same URL with .json
# swapped for .lottie is a 403, so there is no shortcut around it.
#
# Every URL was fetched and checked to be valid Lottie JSON before landing
# here: a dead one renders nothing and reports nothing.
RANK_ANIMATIONS = {
    "1": "https://lottie.host/4864670e-4edb-4a44-a28b-e905efab3ff9/q77y69GlmH.json",  # Emperor — crown
    "2": "https://lottie.host/186bb7b4-0afd-48e0-b52a-3e4ad7a7f30c/EUUmh6M4od.json",  # Archbishop — church
    "3": "https://lottie.host/0f9da473-f1aa-4fe5-b33b-35a6fa83fcae/5NQEpVLMNj.json",  # Earl Marshal — crossed swords
    "4": "https://lottie.host/6777fbc6-debd-4c86-a12a-bfe406f7b067/7rQq9yGFaT.json",  # Baroness — crowned princess
    "5": "https://lottie.host/626b873f-2686-4840-8224-1e06c264e118/407VQ97iml.json",  # Abbess — lit oil lamp
    "6": "https://lottie.host/dcf52a8e-8b1e-49ea-b560-6ba6be6d3ab4/UZdgUoiIfY.json",  # Knight — winged shield
    "7": "https://lottie.host/89771502-7928-4459-9030-8685cc9cfbca/5M1sjS6Vm4.json",  # Seamstress — thread spools
    "8": "https://lottie.host/a546bdf2-7937-4eb1-aad4-3fe8852f37bb/cMrw6IXAC1.json",  # Mason — brick wall
    "9": "https://lottie.host/033ac66a-a5d1-4a55-9790-abf8f042ffd1/lbcNZccv5m.json",  # Cook — chef
    "10": "https://lottie.host/501da59a-db3a-426f-abf8-585d0987f695/FCt4sOfFVb.json",  # Shepherdess — sheep
    "11": "https://lottie.host/35d89d9d-078a-48d8-9d6d-2f94a58331a5/TqwDqHCoUS.json",  # Stonecutter — hammer and nail
    "12": "https://lottie.host/3ae955ff-3886-4491-975e-e60cb5a43b0d/KA3fb31JGe.json",  # Peasant — growing corn
    "13": "https://lottie.host/26b80751-2dc9-4160-a217-856d63d3ea32/vUygNZsrXJ.json",  # Jester — joker with balls
}

# What a player may even SELECT, keyed by the rank they have to beat. Only cards
# that could legally form a play are offered: everything below the lead, plus
# Jesters (wild) and the Pass card. The table is static, so it is built here and
# looked up at play time by the current lead rank.
#
# NO_LEAD_RANK (14) is the "you are leading" case: every real card is available
# and the Pass card is not, because you cannot pass a trick you are starting.
ALL_PLAYABLE = ["r%d" % r for r in range(1, 13)] + ["jester"]
ALLOWED_BY_RANK = {
    str(lead): ([("r%d" % r) for r in range(1, min(lead, JESTER_RANK))]
                + ["jester"]
                + ([PASS_CARD] if lead <= JESTER_RANK else []))
    for lead in range(1, NO_LEAD_RANK + 1)
}


# ------------------------------------------------------------------- deck
def build_deck():
    cards = []
    for rank in range(1, 13):
        cards.append({
            "name": "r%d" % rank,
            "label": "%d %s" % (rank, TITLES[rank]),
            "rank": rank,
            # weight drives hand sort order, so a hand always reads best-first.
            "weight": rank,
            "image": IMAGES["r%d" % rank]["url"],
            "type": "emperor",
            "enlargeOnHover": True,
        })
    cards.append({
        "name": "jester",
        "label": "Jester",
        "rank": JESTER_RANK,
        "weight": JESTER_RANK,
        "image": IMAGES["jester"]["url"],
        "type": "emperor",
        "enlargeOnHover": True,
    })
    # The Pass card. Its own type so it can be recalled without disturbing the
    # playing deck, and a rank far above any real card so it can never look like
    # a cheap lead — the preHandler matches it by NAME, never by rank.
    cards.append({
        "name": PASS_CARD,
        "label": "Pass",
        "rank": PASS_RANK,
        "weight": 0,          # sorts to the front, so it is always in one place
        "image": IMAGES["pass"]["url"],
        "type": PASS_CARD,
        "enlargeOnHover": True,
    })
    counts = {"r%d" % r: r for r in range(1, 13)}
    counts["jester"] = 2
    assert sum(counts.values()) == DECK_SIZE, sum(counts.values())
    return {
        "name": DECK_NAME,
        "cards": cards,
        # 'full' is what gets dealt. The pass pool is drawn from separately and
        # recycled, so it never mixes with the playing deck.
        "sets": {"full": counts, "passes": {PASS_CARD: PASS_POOL}},
    }


# --------------------------------------------------- emeralds reference blocks
# The validator diffs these against emeralds.json, so lift them from the file
# rather than transcribing — a transcription silently rots when emeralds moves.
_EMERALDS = json.load(open(os.path.join(GJ, "emeralds.json")))


def _recolour(obj):
    """Emeralds' block with its per-action colours dropped, everything else verbatim.

    Colour lives in visualSettings for this game and nowhere else, which is how
    the refactored games (Squaffle, Knockout, Braggart) do it. Emeralds predates
    that and paints each notification inline, so its blocks have to be stripped
    rather than recoloured: its welcome notification carries backgroundColor and
    borderColor but no textColor, so rewriting only the keys already present
    repaints the box dark and leaves the text at the inherited near-black.
    The validator strips these three keys from both sides before diffing against
    emeralds, so removing them keeps the reference comparison passing.
    """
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
    """The pre-tutorial welcome notification.

    Lifted from emeralds for its structure — the validator checks that the text
    is a formatString naming the host — but the header has to name THIS game.
    Taking it verbatim shipped a box reading "Welcome to Emeralds!" over an
    Emperor banner.
    """
    act = emeralds_action("createNotification", needle="Welcome to Emeralds!")
    act["payload"]["preset"]["header"] = "Welcome to Emperor!"
    return act


# ------------------------------------------------------------------ helpers
def hand_ranks(player):
    return S("fetchHandField", playerId=player, field="rank")


def hand_size(player):
    return LEN(S("playerHand", playerId=player))


def input_ranks():
    """Ranks of the cards the player has selected, inside a preHandler."""
    return S("fetchCardsField", cards=C("inputCards"), field="rank")


def effective_rank(ranks):
    """The rank a play counts as. Jesters are wild, so a play is worth its
    lowest card; appending the Jester rank also keeps minValue safe on the
    empty selection a pass produces, which matters because logicalOR evaluates
    every argument eagerly."""
    return S("minValue", list=S("append", list=ranks, element=JESTER_RANK))


def one_rank_only(ranks):
    """True when every non-Jester card in the selection shares a rank."""
    return S("lessThanOrEqual",
             arg1=LEN(WITHOUT(S("unique", list=ranks), JESTER_RANK)),
             arg2=1)


def second_best(ranks):
    """The rank of a player's SECOND-best card.

    listsSubtract drops every copy of the best rank, so the length tells us
    whether the player held one of them or several: if exactly one went, the
    next-best is the min of what is left; if several went, the second-best is
    the best rank again. Written this way the answer is right whether
    listsSubtract removes one occurrence or all of them.
    """
    best = S("minValue", list=ranks)
    rest = WITHOUT(ranks, best)
    return IF(EQ(LEN(rest), S("dec", arg=LEN(ranks))),
              S("minValue", list=S("append", list=rest, element=JESTER_RANK)),
              best)


def timed(player, seconds):
    """Full duration for a connected human and for a bot (smart bots think within
    duration - 5 s); 1s for a disconnected human."""
    awake = S("concat", list1=S("allConnectedUsers"), list2=S("allRobotPlayers"))
    return IF(S("contains", list=awake, element=player), seconds, 1)


# The bottom seat, and whether the table is big enough to seat a Little Emperor
# and Little Serf. At three players it is just Emperor, Merchant, Serf.
LAST_SEAT = S("dec", arg=C("numPlayers"))
BIG_TABLE = S("greaterThanOrEqual", arg1=C("numPlayers"), arg2=4)


def rank_role_groups(name, skipCondition=None):
    """Show every player their rank at the table as a fake role.

    The role is derived from the player's index in `order`, so it is built once
    into a list parallel to `players` and then simply read per parallel slot —
    computing the index inside the showFakeRole would repeat the same lookup
    four times over in one action.
    """
    # Resolve the seat once into `seatIdx`, then branch on the cached value —
    # inlining the lookup would repeat it in all four ifElse arms.
    seat = C("seatIdx")
    role_for_seat = IF(
        EQ(seat, 0), "great_emperor",
        IF(EQ(seat, LAST_SEAT), "great_serf",
           IF(AND(BIG_TABLE, EQ(seat, 1)), "little_emperor",
              IF(AND(BIG_TABLE, EQ(seat, S("dec", arg=LAST_SEAT))), "little_serf",
                 "merchant"))))
    return [
        G(name + " (reset)", skipCondition=skipCondition, actions=[
            A("emptyAction", saveValueInCache=[save("rankRoles", [])]),
        ]),
        G(name + " (work out)", skipCondition=skipCondition,
          repeat={"qnt": getc("numPlayers")}, actions=[
            A("emptyAction", saveValueInCache=[
                save("seatIdx", S("indexOf", list=C("order"),
                                  element=AT(C("players"), C("repeatIndex")))),
                save("rankRoles", S("append", list=C("rankRoles"), element=role_for_seat)),
            ]),
        ]),
        G(name, skipCondition=skipCondition,
          parallel={"type": "smart", "qnt": getc("numPlayers")}, actions=[
            A("showFakeRole",
              to=C("players"),
              from_=S("createList", arg1=AT(C("players"), C("spaIndex"))),
              roleId=AT(C("rankRoles"), C("spaIndex"))),
        ]),
    ]


# ------------------------------------------------------------ tax exchange
def lowest_card_name(player):
    """The deck name of the player's single best (lowest-rank) card.

    Rank 13 is the Jester, whose card is not called "r13". A hand that low can
    only happen at the very end of a round, never at tax time, but the branch
    costs nothing and removes the footgun.
    """
    best = S("minValue", list=hand_ranks(player))
    return IF(EQ(best, JESTER_RANK), "jester", fmt("r($1)", best))


def take_best_cards(player_var, qnt, deck, label, skipCondition=None):
    """Move the player's `qnt` lowest cards into `deck`, automatically.

    The tax is not a decision — the rules force the Serf to hand over their best
    cards — so making them click it is a prompt with one legal answer. It is
    computed instead, and the table is told what happened.

    Doing it exactly is the fiddly part: recallCards matches by NAME, so asking
    for a rank takes every copy of it, and a player holding three 5s would
    overpay. So each card is taken in its own pass through a scratch deck: pull
    every copy of the current lowest rank, hand all but one straight back, and
    keep the one. Repeat. That needs no assumption about deck ordering, which
    the alternative (deal 2 off a sorted pile) quietly would.
    """
    groups = []
    for i in range(qnt):
        step = "%s card %d" % (label, i + 1)
        groups.append(G("Tax: pull " + step, skipCondition=skipCondition, actions=[
            A("recallCards", deck=TAX_PICK,
              targets=S("createList", arg1=C(player_var)),
              cardNames=S("createList", arg1=lowest_card_name(C(player_var)))),
        ]))
        # Every copy of that rank came back; the player keeps all but one.
        # Same rank throughout, so which one stays is immaterial.
        spare = S("dec", arg=LEN(S("getDeckCards", deck=TAX_PICK)))
        groups.append(G("Tax: return spares, " + step,
                        skipCondition=_norm_skip(skipCondition or [])
                        + [EQ(LEN(S("getDeckCards", deck=TAX_PICK)), 1)],
                        actions=[
            A("dealDeck", deck=TAX_PICK, sortBy="weight", order="asc",
              qnt=spare, targets=S("createList", arg1=C(player_var))),
        ]))
        groups.append(G("Tax: bank " + step, skipCondition=skipCondition, actions=[
            A("moveCards", type="deck", from_=TAX_PICK, to=deck),
        ]))
    return groups


def tax_group(payer_var, payee_var, qnt, deck, label, skipCondition=None):
    """One tax exchange: the Serf's best cards go up automatically, and the
    Emperor chooses any cards to send back down."""
    cards_phrase = "two best cards" if qnt == 2 else "best card"
    back_phrase = "any two cards" if qnt == 2 else "any card"

    groups = take_best_cards(payer_var, qnt, deck, label, skipCondition)
    groups.append(G("Tax: %s hands up" % label, skipCondition=skipCondition, actions=[
        A("dealDeck", deck=deck, qnt=qnt, sortBy="weight", order="asc",
          targets=S("createList", arg1=C(payee_var))),
    ]))
    groups.append(G("Tax: announce %s" % label, skipCondition=skipCondition, actions=[
        A("createNotification",
          header="Taxes", duration=7,
          to=C("players"),
          text=fmt("<b>($1)</b> hands their %s up to <b>($2)</b>, who now sends "
                   "%s back down." % (cards_phrase, back_phrase),
                   names(S("createList", arg1=C(payer_var))),
                   names(S("createList", arg1=C(payee_var))))),
    ]))
    groups.append(G("Tax: %s returns" % label, skipCondition=skipCondition, actions=[
        A("playCards",
          target=deck + "_back", minCards=qnt, maxCards=qnt,
          playable="availableCards",
          label="You sent back the $(cards)",
          **{"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
             "playList.0": S("createList", arg1=C(payee_var))},
          actor=C(payee_var),
          duration=timed(C(payee_var), 40),
          **{"aiBotContext.enabled": True, "aiBotContext.summary": AI_RULES,
             "aiBotContext.goal": AI_TAX_GOAL},
          notification=fmt("($1), send %s back down to ($2)." % back_phrase,
                           name_of(C(payee_var)), name_of(C(payer_var))),
          postHandler="playOneRandomCard"),
    ]))
    groups.append(G("Tax: %s collects" % label, skipCondition=skipCondition, actions=[
        A("dealDeck", deck=deck + "_back", qnt=qnt, sortBy="weight", order="asc",
          targets=S("createList", arg1=C(payer_var))),
    ]))
    return groups

# ---------------------------------------------------------------- the game
def build_game():
    before = [
        A("changeBackground", image="wallpaper"),
        A("emptyAction", saveValueInCache=[
            save("players", S("allPlayers")),
            save("numPlayers", LEN(S("allPlayers"))),
            save("host", HOST_VALUE),
        ]),
        welcome(),
        emeralds_action("createMixVote"),
        # 'name' names the staging deck script; 'customName' is the handle every
        # other action refers to it by.
        A("createDeck", name=DECK_NAME, customName="emperor", set="full",
          label="draw", counter=True),
        A("shuffleDeck", deck="emperor"),
        # Where a play lands, the lead it becomes, and everything already beaten.
        # createCustomDeck, not createDeck: these are built from scratch.
        # createDeck IMPORTS a deck from the store and its `name` has to be that
        # deck's script name, which is why only `emperor` above uses it.
        A("createCustomDeck", name="play_area", public=False),
        A("createCustomDeck", name="pile", public=True, label="spent", counter=True),
    ]
    for seat in SEATS:
        before.append(A("createCustomDeck", name=seat, public=True, counter=True,
                        inspectDeck=True, enlargeOnHover=True))
    for gap in SPACERS:
        before.append(A("createCustomDeck", name=gap, public=True, counter=False,
                        emptyImage="transparent"))
    # The tax exchange stays private: at the table the Peon hands cards over
    # face to face, and the rest of the room does not get to see what moved.
    for deck in ("tax_high", "tax_high_back", "tax_low", "tax_low_back", TAX_PICK):
        before.append(A("createCustomDeck", name=deck, public=False))
    # Pass cards live in their own imported pile and are recycled, so they never
    # mix into the playing deck or get counted as cards in hand.
    before.append(A("createDeck", name=DECK_NAME, customName="pass_pool",
                    set="passes"))
    before += [
        A("emptyAction", saveValueInCache=[
            # Seating for round one is random; after that it is the finishing order.
            save("order", S("shuffleList", list=C("players"))),
            save("finished", []),
            # Seeded unconditionally: the trick loop feeds `active` to contains(),
            # which errors on a var that has never been written.
            save("active", []),
            save("rankRoles", []),
            save("allowedByRank", ALLOWED_BY_RANK),
            save("tableGaps", TABLE_GAPS),
            save("passedPlayers", []),
            save("tableDims", TABLE_DIMS),
            save("seatOf", {}),
            save("seatNames", {}),
            save("relabel", True),
            save("passStreak", 0),
            save("playAgain", True),
            save("reset", False),
            save("currentMinScore", 0),
        ]),
        A("changeLayout", type="HIGHLIGHT", direction="VERTICAL", percent=35),
        # increaseHandHeight makes hand cards taller, so the strip below the
        # board needs 230 or the hand overlaps the table when it opens.
        A("setImagesRow", maxHeight=230, images=["transparent"]),
        A("showAllPlayersHands"),
        A("showScore", order="highest", from_=C("players"), to=C("players")),
        A("showScore", secondScore=True, format="($1)🃏", from_=C("players"), to=C("players")),
    ]

    loop = []

    # ---- tutorial -------------------------------------------------------
    # Each step is numbered so a learner knows how much is left, and shows the
    # actual cards it is talking about — the rules are entirely about reading
    # rank off a card, so describing them in prose alone is the wrong medium.
    # Image aliases are string literals and belong in preset, never cached.
    loop.append(G("Tutorial", skipCondition=[NOT(C("tutorial"))], actions=[
        A("createNotification",
          header="Emperor — 1 of 4: the ladder", duration=12,
          images=["card_1", "card_7", "card_12"],
          to=C("learners"),
          text="Low numbers are powerful. There is a single <b>1</b>, the "
               "Emperor, and twelve <b>12</b>s, the Peasants — every card tells "
               "you how many of it exist.<br/><br/>Everyone holds a rank at the "
               "table too, from the <b>Great Emperor</b> at the top down to the "
               "<b>Great Serf</b> at the bottom. Your goal each round is simple: "
               "<b>get rid of your whole hand first</b>."),
        A("createNotification",
          header="Emperor — 2 of 4: playing a trick", duration=20,
          images=["card_9", "card_4", "card_pass"],
          to=C("learners"),
          text="The leader plays any number of cards <b>of the same rank</b> — "
               "one 7, or three 9s. Everyone after must play the <b>same number "
               "of cards</b> at a <b>lower rank</b>.<br/><br/>So three <b>9</b>s "
               "can be beaten by three <b>4</b>s — but never by two of them. The "
               "count has to match.<br/><br/>Can't beat it, or don't want to? "
               "Play your <b>Pass</b> card. You always hold one and it comes "
               "straight back — and passing does <b>not</b> put you out of the "
               "trick, so you can come back in later.<br/><br/>If you have "
               "nothing that could possibly beat the lead your turn is skipped "
               "for you. Anyone who has passed is marked in <b>blue</b> until they "
               "play again; the player on turn is marked in <b>red</b>, and anyone "
               "who is out of cards in <b>green</b>.<br/><br/>"
               "Every player has their own pile in the middle, in turn order from "
               "the Great Emperor down: your plays stack on it, the pile of the player "
               "on turn is outlined in gold, and a pass shows as \"passed\" on your pile. "
               "Click a pile to look through it.<br/><br/>Once everyone else has "
               "passed in a row, whoever played last leads the next trick and the "
               "piles are cleared away."),
        A("createNotification",
          header="Emperor — 3 of 4: Jesters are wild", duration=12,
          images=["card_jester", "card_5"],
          to=C("learners"),
          text="The two <b>Jesters</b> are wild. Play one alongside real cards "
               "to pad out a set — two <b>5</b>s and a Jester count as three "
               "5s.<br/><br/>On their own they are rank 13, the worst in the "
               "game, which makes them a fine way to dump a lead nobody wants."),
        A("createNotification",
          header="Emperor — 4 of 4: taxes and revolution", duration=13,
          images=["card_1", "card_2", "card_jester"],
          to=C("learners"),
          text="Before each round the Serfs' <b>best</b> cards go up to the "
               "Emperors automatically — you don't choose, and you can't hold "
               "them back. The Emperors then send <b>any</b> cards of their own "
               "back down.<br/><br/>Unless somebody is dealt <b>both "
               "Jesters</b>: that is a <b>Revolution</b>, and nobody pays a "
               "thing. If it is the Great Serf holding them, the whole table "
               "turns over.<br/><br/>Go out first and you rule next round. Go "
               "out last and you serve."),
        A("emptyAction", saveValueInCache=[save("tutorial", False)]),
    ]))

    # ---- one-time table setup ------------------------------------------
    first_only = [S("greaterThan", arg1=C("gameLoopIndex"), arg2=0)]
    loop.append(G("Build the table", skipCondition=first_only, actions=[
        A("emptyAction", saveValueInCache=[
            save("seatDecks", S("sublist", list=SEATS, start=0, end=C("numPlayers"))),
        ]),
        # The round's tax plays need a widget to exist; "Lay out the table" rebuilds
        # it in turn order once the seating is final.
        A("createGenericCardWidget",
          ratio="0.77", cardback="cardback", backgroundImage=WOOD,
          decks=S("concat", list1=C("seatDecks"),
                  list2=S("getCachedObjectValue", objectName="tableGaps",
                          value=C("numPlayers"), defaultValue=[])),
          dimensions=S("getCachedObjectValue", objectName="tableDims",
                       value=C("numPlayers"), defaultValue=TABLE_DIMS["4"])),
    ]))
    # The roster is fixed for the game, so each player owns the seat pile at their
    # index in `players` for good.
    loop.append(G("Assign seat piles", skipCondition=first_only,
                  repeat={"qnt": getc("numPlayers")}, actions=[
        A("emptyAction", saveValueInCache=[
            save("seatPlayer", AT(C("players"), C("repeatIndex"))),
            save("seatOf", S("setCachedObjectFieldValue", objectName="seatOf",
                             fieldName=C("seatPlayer"), value=AT(C("seatDecks"), C("repeatIndex")))),
            save("seatNames", S("setCachedObjectFieldValue", objectName="seatNames",
                                fieldName=AT(C("seatDecks"), C("repeatIndex")),
                                value=name_of(C("seatPlayer")))),
        ]),
    ]))

    # ---- new round ------------------------------------------------------
    loop.append(G("New round", [
        # Pass cards go home first, by type. A blanket recall would sweep them
        # into the playing deck and they would start being dealt as hand cards.
        A("recallCards", deck="pass_pool", type=PASS_CARD, targets=C("players")),
        A("recallCards", deck="emperor", type="emperor", targets=C("players")),
        # Sweep every deck back, tax decks included: a timed-out tax leaves cards
        # stranded there, and anything not swept is gone from the deck for good.
        A("moveCards", type="deck", to="emperor",
          from_=["pile", "play_area",
                 "tax_high", "tax_high_back", "tax_low", "tax_low_back"] + SEATS),
        A("removeHighlightDecks", decks=C("seatDecks")),
        A("shuffleDeck", deck="emperor"),
        A("emptyAction", saveValueInCache=[
            save("finished", []),
            save("revolutionary", ""),
            save("revolutionCalled", False),
            save("relabel", True),
        ]),
    ]))
    loop.append(relabel_group("Name the piles"))

    # ---- deal -----------------------------------------------------------
    # Eighty cards rarely divide evenly. Everyone gets the floor; the remainder
    # goes to the BOTTOM of the table, so the extra cards land on the players
    # the taxes are about to punish rather than on the Emperor.
    extras = S("remainder", arg1=DECK_SIZE, arg2=C("numPlayers"))
    loop.append(G("Deal", [
        A("dealDeck", deck="emperor", sortBy="weight", order="asc",
          targets=C("players"),
          qnt=S("integerDivide", arg1=DECK_SIZE, arg2=C("numPlayers"))),
        A("dealDeck", deck="emperor", qnt=1, sortBy="weight", order="asc",
          skipCondition=[EQ(extras, 0)],
          targets=S("sublist", list=C("order"),
                    start=S("subtract", arg1=C("numPlayers"), arg2=extras),
                    end=C("numPlayers"))),
        # Everyone should be able to read their hand straight away, well before
        # it is their turn to do anything with it.
        A("showAllPlayersHands"),
    ]))
    # Copies of a rank share one card name, so one pile per name groups them in
    # every hand with a count badge (Ankit 2026-10-01).
    loop.append(G("Card piles", [
        A("setCardsPile", name=name, color=CRIMSON, fontSize=25) for name in ALL_PLAYABLE
    ]))
    loop += hand_count_groups("Cards in hand after the deal")

    # ---- announce the pecking order -------------------------------------
    loop += rank_role_groups("Announce ranks")

    # ---- revolution ------------------------------------------------------
    jesters_of = lambda p: LEN(S("getHandCardsIdsByName", playerId=p, name="jester"))
    loop.append(G("Look for a Revolution",
                  repeat={"qnt": getc("numPlayers")},
                  actions=[
        A("emptyAction", saveValueInCache=[
            save("revolutionary",
                 IF(EQ(jesters_of(AT(C("order"), C("repeatIndex"))), 2),
                    AT(C("order"), C("repeatIndex")),
                    C("revolutionary"))),
        ]),
    ]))
    # The Revolution fires on its own. Asking was a prompt with an obvious
    # answer that stalled every round on one player's click; holding both
    # Jesters simply cancels the taxes, and the table is told after the fact.
    loop.append(G("Revolution fires",
                  skipCondition=[EQ(C("revolutionary"), "")],
                  actions=[
        A("emptyAction", saveValueInCache=[save("revolutionCalled", True)]),
    ]))
    # A Revolution from the very bottom of the table turns it upside down.
    great_rev = AND(C("revolutionCalled"),
                    EQ(C("revolutionary"), AT(C("order"), LAST_SEAT)))
    loop.append(G("Greater Revolution", skipCondition=[NOT(great_rev)], actions=[
        A("createNotification",
          header="GREATER REVOLUTION!", image="banner", duration=8,
          to=C("players"),
          text=fmt("<b>($1)</b> was the Great Serf and held both Jesters. The "
                   "whole table turns over — the Serf is now the Great Emperor, "
                   "and the Emperor is the Serf.", names(S("createList", arg1=C("revolutionary"))))),
        A("emptyAction", saveValueInCache=[
            save("order", S("reverseList", list=C("order"))),
        ]),
    ]))
    loop.append(G("Revolution", actions=[
        A("createNotification",
          header="Revolution!", duration=7,
          to=C("players"),
          text=fmt("<b>($1)</b> revealed both Jesters. No taxes are paid this round.",
                   names(S("createList", arg1=C("revolutionary"))))),
    ], skipCondition=[OR(NOT(C("revolutionCalled")), great_rev)]))
    # Re-announce, because a Greater Revolution just changed everyone's rank.
    loop += rank_role_groups("Re-announce ranks", skipCondition=NOT(great_rev))

    # ---- taxation --------------------------------------------------------
    loop.append(G("Name the taxpayers",
                  skipCondition=[C("revolutionCalled")],
                  actions=[
        A("emptyAction", saveValueInCache=[
            save("greatEmperor", AT(C("order"), 0)),
            save("greatSerf", AT(C("order"), LAST_SEAT)),
            save("littleEmperor", AT(C("order"), 1)),
            save("littleSerf", AT(C("order"), S("dec", arg=LAST_SEAT))),
        ]),
    ]))
    loop += tax_group("greatSerf", "greatEmperor", 2, "tax_high", "Great Serf",
                      skipCondition=C("revolutionCalled"))
    # The lesser pair only exists from four players up.
    loop += tax_group("littleSerf", "littleEmperor", 1, "tax_low", "Little Serf",
                      skipCondition=OR(C("revolutionCalled"), NOT(BIG_TABLE)))

    # Seed the round's turn state HERE, not back in "New round" — a Greater
    # Revolution reverses `order` in between, and these all derive from it.
    # Seeding earlier would leave the old Great Emperor leading and send the
    # turn order round the table backwards.
    loop.append(G("Seat the table", [
        A("emptyAction", saveValueInCache=[
            save("active", getc("order")),
            save("passStreak", 0),
            save("leadRank", NO_LEAD_RANK),
            save("leadCount", 0),
            # Resolve the top seat once; all three start there.
            save("firstSeat", AT(C("order"), 0)),
            save("current", getc("firstSeat")),
            save("lastPlayer", getc("firstSeat")),
            save("outHeir", getc("firstSeat")),
            save("passedPlayers", []),
        ]),
    ]))
    # The table shows every player's pile in TURN order - Great Emperor first, down to
    # the Great Serf - so it is rebuilt each round from the final seating. The spent
    # pile is not shown (Ankit 2026-10-01). 0.77 = the Emeralds / Roundabout card shape.
    loop.append(G("Lay out the table", [
        A("emptyAction", saveValueInCache=[
            save("tableDecks", S("concat",
                                 list1=S("listByDictionary", list=C("order"), dict=C("seatOf")),
                                 list2=S("getCachedObjectValue", objectName="tableGaps",
                                         value=C("numPlayers"), defaultValue=[]))),
        ]),
        A("createGenericCardWidget",
          ratio="0.77", cardback="cardback", backgroundImage=WOOD,
          decks=C("tableDecks"),
          dimensions=S("getCachedObjectValue", objectName="tableDims",
                       value=C("numPlayers"), defaultValue=TABLE_DIMS["4"])),
    ]))
    loop += hand_count_groups("Cards in hand after taxes")
    loop.append(G("Take your seats", [
        A("createNotification",
          header="Play!", duration=6,
          to=C("players"),
          text=fmt("<b>($1)</b> is the Great Emperor and leads. Shed your whole "
                   "hand first to rule the next round.",
                   names(S("createList", arg1=C("order.0"))))),
    ]))

    # ---- the trick loop --------------------------------------------------
    loop.append(build_trick_loop())

    # ---- round end -------------------------------------------------------
    loop.append(G("Round over", [
        # Nobody is on turn during scoring and the play-again vote.
        A("removeAllHighlights"),
        A("emptyAction", saveValueInCache=[
            # Whoever is left holding cards finishes last.
            save("finished", S("concat", list1=C("finished"), element=C("active"))),
        ]),
        A("emptyAction", saveValueInCache=[
            save("order", getc("finished")),
        ]),
    ]))
    loop.append(G("Award points",
                  repeat={"qnt": getc("numPlayers")},
                  actions=[
        # Taking the crown pays DOUBLE the field; everyone below keeps the plain
        # ladder (2nd scores numPlayers-1, down to 1 for last). A linear ladder
        # made winning a round worth exactly one point more than coming second,
        # which is not worth playing for.
        A("updateScore", scores=S("createList", arg1=S(
            "createDict",
            keys=["list", "delta"],
            values=S("createList",
                     arg1=S("createList", arg1=AT(C("finished"), C("repeatIndex"))),
                     arg2=IF(EQ(C("repeatIndex"), 0),
                             S("multiply", arg1=C("numPlayers"), arg2=2),
                             S("subtract", arg1=C("numPlayers"),
                               arg2=C("repeatIndex"))))))),
    ]))
    loop.append(G("The new order", [
        A("createNotification",
          header="The new pecking order", duration=9,
          to=C("players"),
          text=fmt("<b>($1)</b> went out first and is the next Great Emperor. "
                   "<b>($2)</b> went out last and serves as Great Serf.",
                   names(S("createList", arg1=C("order.0"))),
                   names(S("createList", arg1=AT(C("order"), LAST_SEAT))))),
        A("emptyAction", saveValueInCache=[
            save("currentMinScore", S("getMinCurrentScore")),
        ]),
    ]))

    # ---- play again ------------------------------------------------------
    play_again = emeralds_action("createVote", needle="PLAY AGAIN?", where="gameLoop")
    loop.append(G("Another round?", [
        A("removeWidget", id="GenericCardWidget"),
        play_again,
        A("restoreWidget", id="GenericCardWidget"),
    ]))
    reset = _EMERALDS["gameLoop"][12]
    loop.append(G("Reset scores", _recolour(json.loads(json.dumps(reset["actions"]))),
                  skipCondition=[NOT(C("reset"))]))
    loop.append(G("End round", [A("emptyAction")], checkWinCondition=True))
    loop.append(G("Change players", [A("emptyAction")]))

    game = {
        "gameInitOptions": build_init(),
        "visualSettings": {
            # The palette lives HERE and nowhere else. These are the base for
            # every relevant action; an action may override any of them, but a
            # PARTIAL override — a dark backgroundColor with no matching
            # textColor — is how you end up with black text on deep purple.
            # Keeping all colour at this level makes that impossible.
            "backgroundColor": BG,
            "textColor": TEXT,
            "borderColor": BORDER,
            "increaseHandHeight": True,
            "isCardAnimationsOff": True,
            "reorderHandCards": True,
            "cardHandBackgroundImage": WOOD,
        },
        "beforeLoopActions": before,
        "gameLoop": loop,
        "postGameActions": _recolour(json.loads(json.dumps(_EMERALDS["postGameActions"]))),
        "playersWinCondition": {
            "winners": S("getPlayerNamesByIds", ids=S("getPlayersWithMaxScore")),
            "gameOverCondition": NOT(C("playAgain")),
        },
        "winnersInfo": {"userIds": S("getPlayersWithMaxScore")},
    }
    return game


def cannot_beat(player):
    """True when `player` provably has no legal play against the current lead.

    The test Ankit specified: no Jester, and nothing ranked below the lead. It
    is deliberately conservative — it never claims someone is stuck when they
    might have a play — so skipping their turn can't rob them of one. (It does
    not catch the subtler case of holding a lower rank but too few copies to
    match the lead's count; those players still get prompted and can pass.)

    Appending the Pass rank keeps minValue safe on a hand the engine hands back
    empty, and 99 is above every real rank so it never becomes the minimum of a
    hand that still holds cards.
    """
    return AND(
        NOT(C("isLeading")),
        EQ(LEN(S("getHandCardsIdsByName", playerId=player, name="jester")), 0),
        S("greaterThanOrEqual",
          arg1=S("minValue", list=S("append",
                                    list=S("fetchHandField", playerId=player, field="rank"),
                                    element=PASS_RANK)),
          arg2=C("leadRank")),
    )


def hand_count(player):
    """Cards in hand that count for going out (the Pass card does not)."""
    return LEN(WITHOUT(S("fetchHandField", playerId=player, field="name"), PASS_CARD))


def hand_count_update(player):
    """The player's second score = the cards they hold (🃏)."""
    return A("updateScore", scores=S("createList", arg1=S(
        "createDict", keys=["list", "score", "secondScore"],
        values=S("createList", arg1=S("createList", arg1=player), arg2=hand_count(player), arg3=True))))


def hand_count_groups(name):
    return [G(name, repeat={"qnt": getc("numPlayers")}, actions=[
        hand_count_update(AT(C("players"), C("repeatIndex"))),
    ])]


def relabel_group(name):
    """Every seat pile labelled with its owner's name (clears the "passed" marks).
    Runs only when `relabel` is set: at a new round and after each trick."""
    return G(name, skipCondition=[NOT(C("relabel"))],
             repeat={"qnt": getc("numPlayers")}, actions=[
        A("setDeckLabel", deck=AT(C("seatDecks"), C("repeatIndex")),
          label=S("getCachedObjectValue", objectName="seatNames",
                  value=AT(C("seatDecks"), C("repeatIndex")), defaultValue="")),
        A("emptyAction", saveValueInCache=[
            save("relabel", S("lessThan", arg1=S("inc", arg=C("repeatIndex")), arg2=C("numPlayers"))),
        ]),
    ])


def build_trick_loop():
    """The climbing loop: one player acts per pass around the table.

    Three lists carry the round — `active` (still holding cards), `finished`
    (gone out, in order) and `order` (the seating). All are derived from `order`
    by subtraction, so they keep seat order, which is what makes `nextPlayer` on
    them mean the right thing.

    Passing does NOT put you out of the trick: you may pass and come back in
    later on. So the trick ends on a run of consecutive passes long enough to
    have gone all the way round — tracked in `passStreak` — rather than on a
    shrinking set of players.
    """
    ranks_played = S("fetchDeckField", deck="play_area", field="rank")
    played_names = S("fetchDeckField", deck="play_area", field="name")
    input_names = S("fetchCardsField", cards=C("inputCards"), field="name")
    holds_pass = S("contains", list=input_names, element=PASS_CARD)
    leading = C("isLeading")

    turn = A(
        "playCards",
        target="play_area",
        playable="availableCards",
        label="You played the $(cards)",
        # PRESET, not computed. As selectors the engine ignored them and took a
        # single card, so picking three 9s led with one.
        minCards=1,
        maxCards=MAX_PLAY,
        **{"sounds.list": ["soundboard.reminder"], "sounds.waitForSoundEnd": False,
           "playList.0": S("createList", arg1=C("current"))},
        actor=C("current"),
        duration=timed(C("current"), 25),
        **{"aiBotContext.enabled": True, "aiBotContext.summary": AI_RULES,
           "aiBotContext.goal": IF(leading, AI_LEAD_GOAL,
                                   fmt(AI_FOLLOW_FMT, C("leadCount"), C("leadRank")))},
        # Only cards that could legally be part of a play are even selectable:
        # everything below the lead, plus Jesters and the Pass card. The table is
        # static, so it is baked at build time and looked up by the lead's rank.
        **{"playableInclude.cards": S("getCachedObjectValue",
                                      objectName="allowedByRank",
                                      value=C("leadRank"),
                                      defaultValue=ALL_PLAYABLE)},
        notification=IF(
            leading,
            fmt("($1), you lead. Play any number of cards of a single rank.",
                name_of(C("current"))),
            fmt("($1), play ($2) cards below rank ($3) — or play your Pass card.",
                name_of(C("current")), C("leadCount"), C("leadRank"))),
        preHandler={
            "error": "Play the same number of cards as the lead, all of one rank "
                     "(Jesters are wild), and lower than the lead — or play your "
                     "Pass card on its own to sit the trick out.",
            "success": OR(
                # The Pass card, on its own. Matched by NAME: its rank is 99 so
                # it can never be mistaken for a cheap lead.
                AND(EQ(LEN(C("inputCards")), 1), holds_pass,
                    S("greaterThan", arg1=C("leadCount"), arg2=0)),
                AND(
                    S("greaterThan", arg1=LEN(C("inputCards")), arg2=0),
                    # ...and no Pass card smuggled in among real cards, which
                    # would otherwise satisfy the one-rank test on rank 99.
                    NOT(holds_pass),
                    OR(leading, EQ(LEN(C("inputCards")), C("leadCount"))),
                    one_rank_only(input_ranks()),
                    S("lessThan", arg1=effective_rank(input_ranks()),
                      arg2=C("leadRank")),
                ),
            ),
        },
        saveValueInCache=[
            save("numPlayed", LEN(S("getDeckCards", deck="play_area"))),
            # A pass is a card that was played, not an empty selection, so the
            # tell is what landed rather than how much.
            save("wasPass", S("contains", list=played_names, element=PASS_CARD)),
            save("newLeadRank", S("minValue", list=S(
                "append", list=ranks_played, element=NO_LEAD_RANK))),
            save("newLeadCount", getc("numPlayed")),
        ],
        postHandler={
            "handler": "playOneCardByName",
            "params": [{
                "name": "name", "type": "computed",
                "value": IF(
                    C("isLeading"),
                    S("randomElement", list=S(
                        "append",
                        list=WITHOUT(S("fetchHandField", playerId=C("current"),
                                       field="name"), PASS_CARD),
                        element="r12")),
                    PASS_CARD),
            }],
        },
    )

    # The Pass card sits in hand all round, so "no cards left" has to mean no
    # PLAYING cards left — counting the hand raw would never reach zero.
    went_out = EQ(LEN(WITHOUT(S("fetchHandField", playerId=C("current"), field="name"),
                              PASS_CARD)), 0)
    has_pass = S("greaterThan",
                 arg1=LEN(S("getHandCardsIdsByName", playerId=C("current"),
                            name=PASS_CARD)),
                 arg2=0)
    # Everyone but the player who laid the current lead has to have passed. If
    # that player has since gone out they are no longer in `active`, so the
    # whole remaining table has to pass instead.
    threshold = IF(S("contains", list=C("active"), element=C("lastPlayer")),
                   S("dec", arg=LEN(C("active"))), LEN(C("active")))
    trick_over = S("greaterThanOrEqual", arg1=C("passStreak"), arg2=threshold)

    return [
        G("Turn prep", [
            A("emptyAction", saveValueInCache=[
                save("isLeading", EQ(C("leadCount"), 0)),
                save("mustPass", cannot_beat(C("current"))),
                # Default the outcome, so a skipped turn still counts as a pass
                # instead of inheriting the previous player's result.
                save("wasPass", getc("mustPass")),
                # Resolved here rather than inside playCards: that action does
                # not run on a forced pass, and these must be current anyway.
                save("nxt", S("nextPlayer", playersList=C("active"), playerId=C("current"))),
                save("myPile", S("getCachedObjectValue", objectName="seatOf",
                                 value=C("current"), defaultValue=SEATS[0])),
                save("outHeir", S("nextPlayer", playersList=C("active"), playerId=C("current"))),
            ]),
        ]),
        G("Show whose turn it is", [
            A("removeAllHighlights"),
            # Blue marks everyone who has passed this trick (by choice or because
            # nothing could beat the lead); it comes off when they play again...
            A("highlightPlayers", color="blue", listOfPlayers=C("passedPlayers"),
              skipCondition=[EQ(LEN(C("passedPlayers")), 0)]),
            # ...red marks the one player actually on turn...
            A("highlightPlayers", color="red",
              listOfPlayers=S("createList", arg1=C("current")),
              skipCondition=[C("mustPass")]),
            # ...and green marks everyone who has already gone out.
            A("highlightPlayers", color="green", listOfPlayers=C("finished"),
              skipCondition=[EQ(LEN(C("finished")), 0)]),
            # The gold outline sits on the pile of the player whose turn it is.
            A("removeHighlightDecks", decks=C("seatDecks")),
            A("highlightDecks", color=LEAD_GOLD, decks=S("createList", arg1=C("myPile")),
              skipCondition=[C("mustPass")]),
        ]),
        # No notification here: the blue highlight has already said it. Just
        # hold for a beat so the skip is visible rather than instantaneous.
        G("Pause on a skip", skipCondition=[NOT(C("mustPass"))], actions=[
            A("emptyAction",
              **{"sounds.list": ["delay.1000"], "sounds.waitForSoundEnd": True,
                 "playList.0": C("players")}),
        ]),
        G("Hand out a Pass card",
          skipCondition=[OR(has_pass, C("mustPass"))],
          actions=[
            A("dealDeck", deck="pass_pool", qnt=1, sortBy="weight", order="asc",
              targets=S("createList", arg1=C("current"))),
        ]),
        G("Your turn", skipCondition=[C("mustPass")], actions=[turn]),
        G("A play stands", skipCondition=[C("wasPass")], actions=[
            # The play lands on top of the player's own pile; their earlier plays this
            # trick stay underneath. The pile holding the current lead is outlined in gold.
            A("moveCards", type="deck", from_="play_area", to=C("myPile")),
            A("setDeckLabel", deck=C("myPile"), label=name_of(C("current"))),
            hand_count_update(C("current")),

            A("emptyAction", saveValueInCache=[
                save("leadRank", getc("newLeadRank")),
                save("leadCount", getc("newLeadCount")),
                save("lastPlayer", getc("current")),
                # A play breaks the run of passes, and takes the player's blue border off.
                save("passStreak", 0),
                save("passedPlayers", WITHOUT(C("passedPlayers"), C("current"))),
            ]),
        ]),
        G("A pass", skipCondition=[NOT(C("wasPass"))], actions=[
            # The card goes back to the pool rather than onto the pile, and the
            # player is dealt a fresh one before their next turn. On a forced
            # pass nothing was played and this is a no-op.
            A("moveCards", type="deck", from_="play_area", to="pass_pool"),
            # Passing does not put you out of the trick - this label just shows it.
            # A forced pass (nothing could beat the lead) is marked the same way.
            A("setDeckLabel", deck=C("myPile"),
              label=fmt("($1) - passed", name_of(C("current")))),
            A("emptyAction", saveValueInCache=[
                save("passStreak", S("inc", arg=C("passStreak"))),
                save("passedPlayers", IF(S("contains", list=C("passedPlayers"), element=C("current")),
                                         C("passedPlayers"),
                                         S("append", list=C("passedPlayers"), element=C("current")))),
            ]),
        ]),
        G("Out of cards", skipCondition=[NOT(went_out)], actions=[
            A("highlightPlayers", color="green", listOfPlayers=S("createList", arg1=C("current"))),
            A("createNotification",
              header="Out!", duration=5,
              to=C("players"),
              text=fmt("<b>($1)</b> has played their last card.",
                       names(S("createList", arg1=C("current"))))),
            # Take their Pass card back so the hand really is empty.
            A("recallCards", deck="pass_pool", type=PASS_CARD,
              targets=S("createList", arg1=C("current"))),
            A("emptyAction", saveValueInCache=[
                save("finished", S("append", list=C("finished"), element=C("current"))),
                save("active", WITHOUT(C("active"), C("current"))),
            ]),
        ]),
        G("Trick over", skipCondition=[NOT(trick_over)], actions=[
            # Before leadRank is reset below: celebrate on the winner's camera
            # with the animation for the rank that took the trick. Skipped when
            # there was no real lead at all (every player forced to pass).
            A("animateBox",
              skipCondition=[S("greaterThan", arg1=C("leadRank"), arg2=JESTER_RANK)],
              animation=S("toString", value=C("leadRank")),
              userIds=S("createList", arg1=C("lastPlayer")),
              **{"sounds.list": ["soundboard.clap"], "sounds.waitForSoundEnd": False,
                 "playList.0": C("players")}),
            # Who was stuck was true of the lead that just ended, so clear it
            # rather than leave stale blue on the table between tricks.
            A("removeAllHighlights"),
            A("removeHighlightDecks", decks=C("seatDecks")),
            A("moveCards", type="deck", from_=C("seatDecks"), to="pile"),
            A("emptyAction", saveValueInCache=[
                save("leadRank", NO_LEAD_RANK),
                save("leadCount", 0),
                save("passStreak", 0),
                save("relabel", True),
                save("passedPlayers", []),
                # The winner leads again; if they just went out, the seat below
                # them inherits it.
                save("current", IF(S("contains", list=C("active"), element=C("lastPlayer")),
                                   C("lastPlayer"), C("outHeir"))),
            ]),
        ]),
        # The trick is over and every pile is spent: back to plain names.
        relabel_group("Clear pass marks"),
        G("Next player", skipCondition=[trick_over], actions=[
            A("emptyAction", saveValueInCache=[save("current", getc("nxt"))]),
        ]),
        # The break goes LAST, and as an expression rather than a bare false —
        # the same shape Hearts uses. Testing at the top of the pass instead
        # would let one phantom turn run after the round is already decided,
        # because the remaining groups in that pass still execute.
        G("Round finished?", [
            A("emptyAction", saveValueInCache=[
                save("isActionLoop", S("greaterThan", arg1=LEN(C("active")), arg2=1)),
            ]),
        ]),
    ]


HOST_VALUE = IF(S("contains", list=C("players"), element=S("getHostPlayerId")),
                S("createList", arg1=S("getHostPlayerId")),
                S("createList", arg1=C("players.0")))


def build_init():
    rank_roles = [
        ("great_emperor", "Great Emperor"),
        ("little_emperor", "Little Emperor"),
        ("merchant", "Merchant"),
        ("little_serf", "Little Serf"),
        ("great_serf", "Great Serf"),
    ]
    roles = [{
        "roleInfo": {
            "id": "player", "name": "Player",
            "description": "Born to a rank, and out to improve it.",
            "avatar": AVATAR, "team": "all", "prefix": "a ",
        },
        "isDefaultRole": True, "isRequired": False,
    }]
    roles += [{"roleInfo": {"id": rid, "name": nm, "team": "all"},
               "isRequired": False} for rid, nm in rank_roles]
    return {
        "allowRecorder": True,
        "allowSpectatorBecomePlayer": False,
        "allowPlayerBecomeSpectator": False,
        "roleConfirmation": False,
        "useDefaultRoles": True,
        "minPlayers": MIN_PLAYERS,
        "maxPlayers": MAX_PLAYERS,
        "time": 40,
        "aiBotModel": AI_MODEL,
        "aiBotVisionModel": AI_VISION_MODEL,
        "teams": {
            "all": {
                "id": "all", "name": "All",
                "description": "One table, twelve ranks and a very short ladder.",
                "color": "#2B1B4A",
                "roles": ["player"] + [r for r, _ in rank_roles],
            },
        },
        "roles": roles,
        "rolesPreset": {},
        "images": dict({
            "transparent": {"url": TRANSPARENT},
            "cardback": {"url": IMAGES["cardback"]["url"]},
            "wallpaper": {"url": IMAGES["wallpaper"]["url"]},
            "banner": {"url": IMAGES["banner"]["url"]},
            "winner": {"url": WINNER_GIF},
        }, **CARD_IMAGE_ALIASES),
        "animations": RANK_ANIMATIONS,
        "soundboard": {
            "default": {
                "reminder": "https://res.cloudinary.com/liars-club/video/upload/"
                            "audio/reminder.mp4",
                # the clap every trick-taking game plays when a trick is won
                "clap": "https://res.cloudinary.com/liars-club/video/upload/audio/polite_clap.mp3",
            },
        },
    }


# --------------------------------------------------------------- rulebook
def build_describe():
    return {
        "name": "Emperor",
        "demo": False,
        "parallel": False,
        "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",
        "banner": IMAGES["banner"]["url"],
        "description": {
            "summary": "A card game of rank and revolution. Shed your hand first "
                       "to rule the table next round - finish last and pay taxes "
                       "to the people who beat you.",
            "description_title": "Emperor Overview",
            "# Players": "3-8",
            "players": "3-8",
            "Duration": "40 mins",
        },
        "rules": [
            {
                "name": "Basic Rules",
                "icon": "icon.png",
                "content": [
                    {"title": "Overview",
                     "text": "Everyone holds a rank at the table, from the Great "
                             "Emperor at the top down to the Great Serf at the "
                             "bottom. Each round you race to get rid of your whole "
                             "hand. Go out first and you are the Great Emperor "
                             "next round; go out last and you are the Great Serf, "
                             "who pays for the privilege."},
                    {"title": "The deck",
                     "text": "Eighty cards. There is one 1 (the Emperor), two 2s, "
                             "three 3s, and so on down to twelve 12s (the Peasants), "
                             "plus two Jesters. Low numbers are strong. Every card "
                             "tells you how many of it exist, so you always know "
                             "what you are up against."},
                    {"title": "Playing a trick",
                     "text": "The leader plays any number of cards of a single rank "
                             "- one 7, or three 9s. Each player after must play the "
                             "same NUMBER of cards at a LOWER rank. Three 9s can "
                             "be beaten by three 4s, but never by two 4s. You can "
                             "only pick up cards you could legally play, so "
                             "anything above the lead is grayed out. Once everyone "
                             "has passed in a row the trick ends, and whoever "
                             "played last leads the next one."},
                    {"title": "The table",
                     "text": "Every player has their own pile in the middle of the table. "
                             "Whatever you play lands on top of your pile, so you can see "
                             "who played what all through the trick - click a pile to look "
                             "through it. The pile of the player whose turn it is is outlined "
                             "in gold, and a pile reads \"passed\" when its player has just "
                             "passed. The piles are laid out in turn order, Great Emperor "
                             "first. When the trick ends, every pile is cleared away."},
                    {"title": "The Pass card",
                     "text": "You always hold one Pass card. Play it on its own to "
                             "skip your turn - it comes back to you before your "
                             "next turn, and it never counts as part of your hand "
                             "for going out. Passing does NOT put you out of the "
                             "trick: if someone else plays and you can beat them, "
                             "you are back in. You cannot pass a trick you are "
                             "leading, and you cannot mix the Pass card in with "
                             "real cards."},
                    {"title": "Being skipped",
                     "text": "If you hold no Jester and nothing ranked below the "
                             "lead, you cannot possibly play, so your turn is "
                             "skipped for you rather than made you sit through it. "
                             "That counts as a pass. Anyone who has passed is marked in "
                             "blue until they play again; the player actually on turn "
                             "is marked in red."},
                    {"title": "Jesters",
                     "text": "The two Jesters are wild. Play them alongside real "
                             "cards to make up the numbers - two 5s and a Jester "
                             "count as three 5s. Played on their own they are rank "
                             "13, the worst in the game, which makes them a fine way "
                             "to dump a lead nobody wants."},
                    {"title": "Taxes",
                     "text": "Before each round the Great Serf's two best cards go "
                             "to the Great Emperor, and the Little Serf's best card "
                             "to the Little Emperor. This is automatic - the tax "
                             "takes exactly your lowest numbers, so there is nothing "
                             "to decide and nothing to hold back. Each Emperor then "
                             "chooses any cards of their own to send back down."},
                    {"title": "Scoring",
                     "text": "Taking the crown is worth double the table: go out "
                             "first and you score twice the number of players. "
                             "Everyone below that scores on a plain ladder - one "
                             "less than the player count for second, down to a "
                             "single point for finishing last. So at six players "
                             "the round pays 12 for first and 5 for second. The "
                             "highest total when the table stops playing wins."},
                ],
            },
            {
                "name": "Advanced Rules",
                "icon": "icon.png",
                "content": [
                    {"title": "Revolution",
                     "text": "If anyone is dealt both Jesters, a Revolution fires "
                             "before taxes are paid and nobody pays anything that "
                             "round. It is automatic - there is nothing to call. It "
                             "fires even when the taxes were about to go your way, "
                             "which is the price of holding both Jesters."},
                    {"title": "Greater Revolution",
                     "text": "If the player holding both Jesters is the Great "
                             "Serf, the Revolution is a Greater one and turns the "
                             "whole table upside down: the seating order reverses, "
                             "so the Great Serf becomes the Great Emperor and the "
                             "Emperor drops to the bottom. No taxes are paid."},
                    {"title": "Uneven hands",
                     "text": "Eighty cards rarely divide evenly. The spare cards go "
                             "to the bottom of the table, so the players about to be "
                             "taxed get a little more to work with."},
                    {"title": "Three players",
                     "text": "At a table of three there is no Little Emperor or "
                             "Little Serf - just the Great Emperor, a Merchant and "
                             "the Great Serf, with the single two-card tax between "
                             "top and bottom."},
                ],
            },
        ],
        "tags": ["card game", "strategic", "player elimination", "new"],
    }


def main():
    deck = build_deck()
    game = build_game()
    # No in-game tutorials since 2026-11-26 (Quick Rules replace them): strip the one this builder makes.
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '../remove_tutorials'))
    from remove_tutorials import strip_tutorial
    game = strip_tutorial(game)
    describe = build_describe()
    for fname, obj in (("emperor_cards.json", deck),
                       ("emperor.json", game),
                       ("emperor_describe.json", describe)):
        path = os.path.join(GJ, fname)
        with open(path, "w") as f:
            json.dump(obj, f, indent=1)
            f.write("\n")
        print("wrote %-32s %7d bytes" % (fname, os.path.getsize(path)))


if __name__ == "__main__":
    main()
