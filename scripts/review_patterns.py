"""Ankit's play-test conventions (2026-09-27), applied to a finished game dict.

Each 2026-batch generator calls apply(game, opts) right before writing its JSON,
so the fixes live in the generator and survive every rebuild. Memory note:
feedback-new-game-review-conventions.

  cadence        the play-again host vote only every N rounds: an int, or
                 "players" (N = current player count, for rotating-role games)
  sound_first    a sound that sat on the notification AFTER an animateBox now
                 starts just before the animation (waitForSoundEnd false)
  hover          enlargeOnHover on every custom deck and every text card
  vertical       text inputs vertical, with a vertical layout just before them
"""
import copy
import os
import json
import re

LAYOUT = {"key": "changeLayout", "payload": {"preset": {"type": "HIGHLIGHT", "direction": "VERTICAL", "percent": 50}}}


def _P(name, value):
    return {"name": name, "type": "preset", "value": value}


def _C(name, var):
    return {"name": name, "type": "cached", "value": var}


def _groups(gl):
    for g in gl:
        if isinstance(g, list):
            yield from _groups(g)
        elif isinstance(g, dict):
            yield g


def _all_actions(o):
    if isinstance(o, dict):
        if isinstance(o.get("key"), str):
            yield o
        for v in o.values():
            yield from _all_actions(v)
    elif isinstance(o, list):
        for v in o:
            yield from _all_actions(v)


GROUP_ORDER = ["name", "turnPlayersToSpectators", "turnSpectatorsToPlayers", "skipCondition", "repeat", "parallel",
               "checkWinCondition", "actions"]


def _reorder(d, order):
    """Rewrite dict d in place with keys in the validator's canonical order (unknown keys keep their place at the end)."""
    items = list(d.items())
    d.clear()
    for k in order:
        for kk, v in items:
            if kk == k:
                d[kk] = v
    for kk, v in items:
        if kk not in d:
            d[kk] = v


def _is_play_again(a):
    return a.get("key") == "createVote" and ("resetScoresKeepScoresTargets" in json.dumps(a) or "Reset scores" in json.dumps(a))


def cadence(game, every, report, force_if=None):
    """force_if: a cached boolean that forces the vote this round anyway (e.g. classicOver)."""
    target = _C("arg2", "numPlayers") if every == "players" else _P("arg2", int(every))
    grp = next(g for g in _groups(game["gameLoop"]) if any(_is_play_again(a) for a in g.get("actions", [])))
    assert "skipCondition" not in grp, "play-again group already has a skipCondition"
    too_soon = {"selector": "lessThan", "params": [_C("arg1", "roundsSinceVote"), target]}
    if force_if:
        too_soon = {"selector": "logicalAND", "params": [
            {"name": "arg1", "type": "computed", "value": too_soon},
            {"name": "arg2", "type": "computed", "value": {"selector": "logicalNOT", "params": [_C("arg", force_if)]}}]}
    grp["skipCondition"] = [too_soon]
    grp["actions"].append({"key": "emptyAction", "saveValueInCache": [{"name": "roundsSinceVote", "value": 0}]})
    _reorder(grp, GROUP_ORDER)
    game["gameLoop"].insert(0, {"name": "Count rounds", "actions": [{"key": "emptyAction", "saveValueInCache": [
        {"name": "roundsSinceVote", "value": {"selector": "inc", "params": [_C("arg", "roundsSinceVote")]}}]}]})
    game["beforeLoopActions"].append({"key": "emptyAction", "saveValueInCache": [{"name": "roundsSinceVote", "value": 0}]})
    # the reset flag outlives a skipped vote: clear it once the scores are reset
    for g in _groups(game["gameLoop"]):
        if "reset" in json.dumps(g.get("skipCondition", "")) and any(a.get("key") == "updateScore" for a in g["actions"]):
            g["actions"].append({"key": "emptyAction", "saveValueInCache": [{"name": "reset", "value": False}]})
    report.append("cadence: play-again every %s rounds (group '%s')" % (every, grp["name"]))


def _sound_keys(a):
    p = a.get("payload") or {}
    return {sect: [k for k in (p.get(sect) or {}) if k.startswith("sounds.") or k.startswith("playList.")]
            for sect in ("preset", "cached", "computed")}


def sound_first(game, report):
    moved = 0
    for g in _groups(game["gameLoop"]):
        acts = g.get("actions", [])
        i = 0
        while i < len(acts) - 1:
            anim, notif = acts[i], acts[i + 1]
            if anim.get("key") == "animateBox" and notif.get("key") == "createNotification":
                sk = _sound_keys(notif)
                has_sound = any("sounds.list" in ks for ks in sk.values())
                anim_sound = any("sounds.list" in ks for ks in _sound_keys(anim).values())
                prev_dep = "isPrevActionSkipped" in json.dumps(notif.get("skipCondition", ""))
                if has_sound and not anim_sound and not prev_dep:
                    snd = {"key": "emptyAction"}
                    if "skipCondition" in notif:
                        snd["skipCondition"] = copy.deepcopy(notif["skipCondition"])
                    payload = {}
                    for sect, ks in sk.items():
                        for k in ks:
                            payload.setdefault(sect, {})[k] = notif["payload"][sect].pop(k)
                        if sect in notif["payload"] and not notif["payload"][sect]:
                            del notif["payload"][sect]
                    payload.setdefault("preset", {})["sounds.waitForSoundEnd"] = False
                    _reorder(payload, ["preset", "cached", "computed"])
                    snd["payload"] = payload
                    acts.insert(i, snd)
                    moved += 1
                    i += 1
            i += 1
    report.append("sound_first: %d sound(s) moved in front of their animation" % moved)


def hover(game, report):
    n_deck = n_card = 0
    for a in _all_actions(game):
        pre = (a.get("payload") or {}).get("preset")
        if a["key"] == "createCustomDeck" and pre is not None and not pre.get("enlargeOnHover"):
            pre["enlargeOnHover"] = True
            n_deck += 1
        if a["key"] == "createCard":
            p = a.setdefault("payload", {})
            has_text = any("cardText" in (p.get(s) or {}) for s in ("preset", "cached", "computed"))
            if has_text and not (p.get("preset") or {}).get("enlargeOnHover"):
                p.setdefault("preset", {})["enlargeOnHover"] = True
                n_card += 1
    report.append("hover: enlargeOnHover on %d deck(s) and %d text card action(s)" % (n_deck, n_card))


def _team_layout(game):
    """The game's own top/bottom (red left / blue right) changeLayout from beforeLoopActions, when it
    has two or more real teams - inserting the bare LAYOUT there mixes the teams on screen
    (Ankit, One Word 2026-10-02)."""
    teams = [t for t in game["gameInitOptions"].get("teams", {}) if t != "all"]
    if len(teams) < 2:
        return None
    for a in game.get("beforeLoopActions", []):
        p = a.get("payload") or {}
        if a.get("key") == "changeLayout" and {"top", "bottom"} <= (set(p.get("cached", {})) | set(p.get("computed", {}))):
            return a
    return None


def vertical(game, report):
    n = 0
    layout = copy.deepcopy(_team_layout(game) or LAYOUT)
    layout.pop("skipCondition", None)
    layout.pop("saveValueInCache", None)
    for g in _groups(game["gameLoop"]):
        acts = g.get("actions", [])
        i = 0
        while i < len(acts):
            a = acts[i]
            pre = (a.get("payload") or {}).get("preset") or {}
            if a.get("key") == "createInput" and pre.get("type", "text") == "text" and pre.get("vertical") is not True:
                a.setdefault("payload", {}).setdefault("preset", {})["vertical"] = True
                prev = acts[i - 1] if i else None
                if "parallel" not in g and not (prev and prev.get("key") == "changeLayout"):
                    acts.insert(i, copy.deepcopy(layout))
                    i += 1
                n += 1
            i += 1
    report.append("vertical: %d text input(s) made vertical" % n)


def timers(game, minimums, report):
    """minimums: {group name: seconds}. Raises the preset duration of every vote / click / input in
    those groups to at least that many seconds (Ankit: 'very hard to read everything in time')."""
    n = 0
    for g in _groups(game["gameLoop"]):
        if g.get("name") not in minimums:
            continue
        for a in g.get("actions", []):
            pre = (a.get("payload") or {}).get("preset") or {}
            d = pre.get("duration")
            if a.get("key") in ("createVote", "selectCentralWidgetDeck", "createCardVote", "createInput") \
                    and isinstance(d, (int, float)) and d < minimums[g["name"]]:
                pre["duration"] = minimums[g["name"]]
                n += 1
    missing = set(minimums) - {g.get("name") for g in _groups(game["gameLoop"])}
    assert not missing, "timer groups not found: %s" % missing
    report.append("timers: %d duration(s) raised" % n)


def bots(game, slug, report):
    """Smart bots on every text createInput of the groups listed in review_bots.BOTS[slug]."""
    import review_bots
    spec = review_bots.BOTS[slug]
    gio = game["gameInitOptions"]
    gio.setdefault("aiBotModel", review_bots.MODEL)
    gio.setdefault("aiBotVisionModel", review_bots.VISION_MODEL)
    done = set()
    n = 0
    for g in _groups(game["gameLoop"]):
        if g.get("name") not in spec:
            continue
        summary, goal = spec[g["name"]]
        for a in g.get("actions", []):
            pre = (a.get("payload") or {}).get("preset") or {}
            if a.get("key") == "createInput" and pre.get("type", "text") == "text":
                pre = a["payload"].setdefault("preset", {})
                pre["aiBotContext.enabled"] = True
                pre["aiBotContext.summary"] = summary
                pre["aiBotContext.goal"] = goal
                n += 1
                done.add(g["name"])
    missing = set(spec) - done
    assert not missing, "bot groups without a text input: %s" % missing
    report.append("bots: aiBotContext on %d text input(s)" % n)


# ── American spelling (Ankit 2026-09-30: the audience is mostly American) ─────
# Whole words only, and only inside player-facing prose: a string is treated as prose
# when it contains whitespace or markup. Single-token strings are left alone because
# they are usually identifiers (a card field "colour", a deck "flavour_1", a cache key),
# and camelCase / snake_case names never match a whole-word boundary anyway.
_US_STEMS = [
    # (British stem, American stem, allowed suffixes)
    ("colour", "color", ["", "s", "ed", "ful", "fully", "ing", "less", "way", "ways"]),
    ("favourite", "favorite", ["", "s"]),
    ("favour", "favor", ["", "s", "ed", "ing", "able"]),
    ("flavour", "flavor", ["", "s", "ed", "ing", "ful", "less"]),
    ("neighbour", "neighbor", ["", "s", "hood", "hoods", "ing", "ly"]),
    ("honour", "honor", ["", "s", "ed", "ing", "able"]),
    ("behaviour", "behavior", ["", "s", "al"]),
    ("humour", "humor", ["", "s", "ed", "less"]),
    ("rumour", "rumor", ["", "s", "ed"]),
    ("armour", "armor", ["", "s", "ed", "y"]),
    ("labour", "labor", ["", "s", "ed", "ing", "er", "ers"]),
    ("odour", "odor", ["", "s", "less"]),
    ("harbour", "harbor", ["", "s", "ed", "ing"]),
    ("savour", "savor", ["", "s", "ed", "ing", "y"]),
    ("endeavour", "endeavor", ["", "s", "ed", "ing"]),
    ("vapour", "vapor", ["", "s"]),
    ("centre", "center", ["", "s", "d"]),
    ("metre", "meter", ["", "s"]),
    ("litre", "liter", ["", "s"]),
    ("theatre", "theater", ["", "s"]),
    ("fibre", "fiber", ["", "s"]),
    ("grey", "gray", ["", "s", "ish", "er", "est"]),
    ("jewellery", "jewelry", [""]),
    ("pyjama", "pajama", ["", "s"]),
    ("aeroplane", "airplane", ["", "s"]),
    ("tyre", "tire", ["", "s"]),
    ("defence", "defense", ["", "s", "less"]),
    ("licence", "license", ["", "s"]),
    ("programme", "program", ["", "s"]),
    ("labell", "label", ["ed", "ing"]),
    ("cancell", "cancel", ["ed", "ing"]),
    ("travell", "travel", ["ed", "ing", "er", "ers"]),
    ("modell", "model", ["ed", "ing"]),
    ("practis", "practic", ["e", "ed", "es", "ing"]),
]
for _stem in ("recogn", "apolog", "memor", "organ", "real", "summar", "categor", "priorit", "visual", "minim",
              "maxim", "custom", "final", "critic", "special", "emphas", "personal", "optim", "standard",
              "character", "familiar", "sympath", "fantas", "theor"):
    _US_STEMS.append((_stem + "is", _stem + "iz", ["e", "ed", "es", "ing", "ation", "ations", "er", "ers"]))
for _stem in ("analy", "paraly", "cataly"):
    _US_STEMS.append((_stem + "s", _stem + "z", ["e", "ed", "es", "ing"]))

_US_MAP = {}
for _uk, _us, _sufs in _US_STEMS:
    for _s in _sufs:
        _US_MAP[_uk + _s] = _us + _s
_US_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, _US_MAP), key=len, reverse=True)) + r")\b", re.I)


def _us_word(m):
    w = m.group(0)
    us = _US_MAP[w.lower()]
    if w.isupper():
        return us.upper()
    if w[0].isupper():
        return us[0].upper() + us[1:]
    return us


def _is_prose(s):
    return any(ch.isspace() for ch in s) or "<" in s


def americanize(obj, counter=None):
    """Return obj with British spellings in player-facing prose rewritten to American."""
    if isinstance(obj, dict):
        return {k: americanize(v, counter) for k, v in obj.items()}
    if isinstance(obj, list):
        return [americanize(v, counter) for v in obj]
    # a lone Capitalised / UPPER British word is a display value ("Pyjamas" as an answer, "Favour" as a
    # card-type name); identifiers here are lowercase, snake_case or camelCase and stay untouched
    lone_display = isinstance(obj, str) and _US_RE.fullmatch(obj) and not obj.islower()
    if isinstance(obj, str) and (_is_prose(obj) or lone_display) and not obj.startswith("http"):
        new = _US_RE.sub(_us_word, obj)
        if counter is not None and new != obj:
            counter[0] += len(_US_RE.findall(obj))
        return new
    return obj


# ── sounds only on actions that play them ─────────────────────────────────────
# "sound payload invalid" (Ankit, Expired 2026-09-30): only these action types carry sounds in the
# established games. A sound put on any other action (createGenericCardWidget, dealDeck ...) moves
# onto an emptyAction inserted just before it, with the same skipCondition.
SOUND_OK = {"animateBox", "changeBackground", "createCardVote", "createConfirmation", "createDrawing", "createInput",
            "createMixVote", "createNotification", "createOneWordClue", "createVote", "emptyAction", "killPlayers",
            "moveCards", "playCards", "selectCentralWidgetDeck", "showRole"}


def _sound_fields(action):
    out = {}
    for part in ("preset", "cached", "computed"):
        blk = action.get("payload", {}).get(part, {})
        for k in [k for k in blk if k.startswith("sounds.") or k.startswith("playList.")]:
            out.setdefault(part, {})[k] = blk.pop(k)
        if part in action.get("payload", {}) and not blk:
            del action["payload"][part]
    return out


def _fix_action_list(actions, report, ok=SOUND_OK):
    i = 0
    while i < len(actions):
        a = actions[i]
        if isinstance(a, dict) and a.get("key") and a["key"] not in ok and \
                any(k.startswith("sounds.") for part in a.get("payload", {}).values()
                    if isinstance(part, dict) for k in part):
            fields = _sound_fields(a)
            carrier = {"key": "emptyAction"}
            if "skipCondition" in a:
                carrier["skipCondition"] = copy.deepcopy(a["skipCondition"])
            carrier["payload"] = {p: fields[p] for p in ("preset", "cached", "computed") if p in fields}
            actions.insert(i, carrier)
            report.append("sound moved off %s onto an emptyAction" % a["key"])
            i += 1
        i += 1


def safe_sounds(game, report, ok=SOUND_OK):
    """ok = the action types allowed to carry a sound. opts["sounds_on_empty"] narrows it to emptyAction
    alone: every sound then plays from its own emptyAction right before its action (Hot Streak kept
    raising "sound payload invalid" with sounds on inputs / clicks / pop-ups, Ankit 2026-10-02)."""
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("actions"), list):
                _fix_action_list(o["actions"], report, ok)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for k in ("beforeLoopActions", "turnPlayerToSpectatorActions", "turnSpectatorToPlayerActions", "postGameActions"):
        if isinstance(game.get(k), list):
            _fix_action_list(game[k], report, ok)
    walk(game.get("gameLoop", []))


_ROBOTS_AWAKE = {"selector": "concat", "params": [
    {"name": "list1", "type": "computed", "value": {"selector": "allConnectedUsers"}},
    {"name": "list2", "type": "computed", "value": {"selector": "allRobotPlayers"}}]}


def bots_awake(game, report):
    """Bots count as connected (Ankit 2026-10-01: smart bots think within duration - 5 s, and a
    "connected ? N : 1" timer gave them 1 s). Rewrites every contains(allConnectedUsers, x) to
    contains(allConnectedUsers + allRobotPlayers, x). Idempotent."""
    n = [0]

    def walk(o):
        if isinstance(o, dict):
            if o.get("selector") == "contains":
                for p in o.get("params", []):
                    if p.get("name") == "list" and p.get("type") == "computed" \
                            and p.get("value") == {"selector": "allConnectedUsers"}:
                        p["value"] = copy.deepcopy(_ROBOTS_AWAKE)
                        n[0] += 1
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(game)
    if n[0]:
        report.append("bots awake: %d connected-check(s) now include allRobotPlayers" % n[0])


# ── sound gaps (Ankit 2026-10-02: "Sound payload invalid") ─────────────────────
# The client plays ONE sound at a time; a sound arriving before the previous one has started rejects its play()
# and shows the "Sound payload invalid" toast (memory: ludio-sound-payload-invalid). Fix proven on prod in
# Switcheroo / Hot Streak / Expired / Triplets: after a sound that does not wait, hold the game for the sound's
# length before the next sound can fire, unless a player-input action sits in between.
SOUND_LENGTHS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sound_lengths.json")
MAX_GAP_SOUND = 10.0      # longer = background music: never wait on it
BLOCKING = {"createVote", "createInput", "createKeyboard", "playCards", "selectCentralWidgetDeck", "createCardVote", "createMixVote",
            "setMasterClue", "teamTurn", "createDrawing", "createConfirmation", "createOneWordClue", "setBet",
            "selectRow"}


def _payload_sound_aliases(a):
    """Every soundboard alias the action may play (sounds.list can be computed: take all candidates)."""
    out = []
    for part in ((a.get("payload") or {}).get(p) or {} for p in ("preset", "cached", "computed")):
        for k, v in part.items():
            if k == "sounds.list" or k.startswith("sounds.list."):
                for s in re.findall(r"soundboard\.([A-Za-z0-9_]+)", json.dumps(v)):
                    out.append(s)
    return out


def _waits_for_sound(a):
    pre = (a.get("payload") or {}).get("preset") or {}
    return pre.get("sounds.waitForSoundEnd") is True or pre.get("sounds.waitForSoundsEnd") is True


def _delay_of(a):
    pre = (a.get("payload") or {}).get("preset") or {}
    if a.get("key") in ("emptyAction", "animateBox") and isinstance(pre.get("delay"), (int, float)):
        return float(pre["delay"])
    if a.get("key") == "createNotification" and pre.get("isBlocking") is True and isinstance(pre.get("duration"), (int, float)):
        return float(pre["duration"])
    return 0.0


def _skip_key(skip):
    """(var, value) for a skip of the shape NOT(var == value) - i.e. "runs only when var is value"; else None."""
    s = skip[0] if isinstance(skip, list) and len(skip) == 1 else skip
    try:
        if s["selector"] != "logicalNOT":
            return None
        inner = s["params"][0]["value"]
        if inner.get("selector") != "equals":
            return None
        a, b = inner["params"]
        if a["type"] == "cached" and b["type"] == "preset":
            return (a["value"], json.dumps(b["value"]))
        if b["type"] == "cached" and a["type"] == "preset":
            return (b["value"], json.dumps(a["value"]))
    except (KeyError, IndexError, TypeError, AttributeError):
        return None
    return None


EVERYONE = {"players", "allUsers", "allPlayers"}


def _audience(a):
    """The cached var(s) naming who hears the sound, or None when it can't be told (computed / unknown)."""
    p = a.get("payload") or {}
    cached = p.get("cached") or {}
    vs = {v for k, v in cached.items() if k.startswith("playList.") and isinstance(v, str)}
    if any(k.startswith("playList.") for k in (p.get("computed") or {})) or not vs:
        return None
    return {v.split(".")[0] for v in vs}


def _may_overlap(a, b):
    """Two sounds can collide only on a client that hears both. Different named lists (e.g. ctrlPlayers vs
    otherPlayers) are taken as different people; everyone-lists and unknown audiences overlap with anything."""
    xa, xb = _audience(a), _audience(b)
    if xa is None or xb is None or xa & EVERYONE or xb & EVERYONE:
        return True
    return bool(xa & xb)


def _exclusive(skip_a, skip_b):
    """True when two actions can never both run: each runs only for a different value of the same variable."""
    ka, kb = _skip_key(skip_a), _skip_key(skip_b)
    return bool(ka and kb and ka[0] == kb[0] and ka[1] != kb[1])


def _stream(gl, out, conditional=False):
    """Flatten the gameLoop to (action, its list, its group) in play order; a parallel group is one opaque item."""
    for g in gl:
        if isinstance(g, list):
            _stream(g, out, conditional)
        elif isinstance(g, dict):
            if "parallel" in g:
                out.append((None, None, g))
                continue
            for a in g.get("actions", []):
                out.append((a, g["actions"], g))
    return out


def anim_delay(sound_seconds):
    """animateBox delay for the sound played alongside it: its length rounded, never below 1 or above 3."""
    return min(3, max(1, round(sound_seconds)))


def _is_sound_carrier(a):
    """An emptyAction that only plays a sound (the 'sound first' half of a sound + animation pair)."""
    if not isinstance(a, dict) or a.get("key") != "emptyAction" or "saveValueInCache" in a:
        return False
    keys = [k for part in ((a.get("payload") or {}).get(p) or {} for p in ("preset", "cached", "computed")) for k in part]
    return bool(keys) and all(k.startswith(("sounds", "playList")) for k in keys)


def _paired_animation(stream, i):
    """The animateBox a sound at stream[i] plays alongside: reached through a run of sound-only emptyActions
    in the same list (conditional variants of one cue), else None."""
    a, lst, _ = stream[i]
    if not _is_sound_carrier(a):
        return None
    for j in range(i + 1, len(stream)):
        b, blst, _ = stream[j]
        if b is None or blst is not lst:
            return None
        if b.get("key") == "animateBox":
            return b
        if not _is_sound_carrier(b):
            return None
    return None


def sound_gaps(game, report):
    lengths = json.load(open(SOUND_LENGTHS)) if os.path.exists(SOUND_LENGTHS) else {}
    board = ((game.get("gameInitOptions") or {}).get("soundboard") or {}).get("default") or {}

    def length_of(a):
        ls = []
        for alias in _payload_sound_aliases(a):
            u = board.get(alias)
            if u is None or lengths.get(u) is None:
                ls.append(None)
            else:
                ls.append(lengths[u])
        return ls

    added, unknown = [], set()
    # sound + animation: the sound goes FIRST on its own emptyAction (no wait), then the animateBox (Ankit's rule,
    # Switcheroo 2026-10-02) - a sound riding on the animateBox loads late and trails it
    split = 0
    for g in _groups(game.get("gameLoop", [])):
        if "parallel" in g:
            continue
        acts = g.get("actions", [])
        i = 0
        while i < len(acts):
            a = acts[i]
            if a.get("key") == "animateBox" and _payload_sound_aliases(a):
                fields = _sound_fields(a)
                carrier = {"key": "emptyAction"}
                if "skipCondition" in a:
                    carrier["skipCondition"] = copy.deepcopy(a["skipCondition"])
                carrier["payload"] = {p: fields[p] for p in ("preset", "cached", "computed") if p in fields}
                carrier["payload"].setdefault("preset", {})["sounds.waitForSoundEnd"] = False
                acts.insert(i, carrier)
                split += 1
                i += 1
            i += 1
    stream = _stream(game.get("gameLoop", []), [])
    # walk backwards so inserting into a list never shifts an item we have yet to visit
    for i in range(len(stream) - 1, -1, -1):
        a, lst, grp = stream[i]
        if a is None or not _payload_sound_aliases(a) or _waits_for_sound(a) or a.get("key") in BLOCKING:
            continue
        ls = length_of(a)
        if None in ls:
            unknown.update(al for al in _payload_sound_aliases(a) if board.get(al) is None or lengths.get(board.get(al)) is None)
            continue
        L = max(ls)
        if L > MAX_GAP_SOUND:
            continue
        anim = _paired_animation(stream, i)
        if anim is not None and isinstance(((anim.get("payload") or {}).get("preset") or {}).get("delay"), (int, float)):
            continue                                           # the animation's own delay already covers its sound
        waited, collide_at = 0.0, None
        for j in range(i + 1, len(stream)):
            b, blst, bgrp = stream[j]
            if b is None:                                      # a parallel block: players act, nothing to chain onto
                break
            a_skip, b_skip = a.get("skipCondition"), b.get("skipCondition")
            if a_skip is not None and b_skip is not None and _exclusive(a_skip, b_skip):
                continue                                       # never runs alongside this sound
            if _payload_sound_aliases(b):
                if not _may_overlap(a, b):
                    continue
                collide_at = j
                break
            # a delay counts when it surely runs with this sound: unconditional in a group that ran, or the same skip
            same_context = bgrp is grp or not bgrp.get("skipCondition")
            if (same_context and b_skip is None) or (b_skip is not None and b_skip == a_skip):
                waited += _delay_of(b)
            if waited >= L - 0.05:
                break
            if b.get("key") in BLOCKING and ((same_context and b_skip is None) or (b_skip is not None and b_skip == a_skip)):
                break
        else:
            collide_at = len(stream)                           # end of the loop: the next iteration may open with a sound
        if collide_at is None or waited >= L - 0.05:
            continue
        if anim is not None:
            # sound + animation: the wait goes ON the animateBox as its delay = the sound's length, rounded,
            # 1-3 s (Ankit 2026-10-03: the engine doesn't hold for the animation itself, and past ~3 s a clip's
            # tail doesn't matter). No separate gap action.
            p = anim.setdefault("payload", {})
            if "preset" not in p:
                anim["payload"] = p = {"preset": {}, **p}
            p["preset"]["delay"] = anim_delay(L)
            added.append("%s/animateBox delay %ds" % (grp.get("name"), p["preset"]["delay"]))
            continue
        gap = round(max(0.3, L - waited) + 0.05, 1)
        filler = {"key": "emptyAction"}
        if "skipCondition" in a:
            filler["skipCondition"] = copy.deepcopy(a["skipCondition"])
        filler["payload"] = {"preset": {"delay": gap}}
        # same list as the sound: just before the colliding action (after any visuals that share the sound,
        # e.g. sound -> animateBox -> gap); otherwise at the end of the sound's own group
        if collide_at < len(stream) and stream[collide_at][1] is lst:
            pos = lst.index(stream[collide_at][0])
        else:
            pos = len(lst)
        # never split an isPrevActionSkipped chain: the gap would become the "previous action"
        while pos < len(lst) and "isPrevActionSkipped" in json.dumps(lst[pos].get("skipCondition", "")):
            pos += 1
        lst.insert(pos, filler)
        added.append("%s/%s +%.1fs" % (grp.get("name"), a.get("key"), gap))
    report.append("sound gaps: %d sound(s) moved off animateBox, %d gap(s) added%s%s" % (split, len(added), (" (" + "; ".join(reversed(added)) + ")") if added else "",
                                                (" | UNKNOWN sound alias: %s" % sorted(unknown)) if unknown else ""))
    return added


def apply_sound_gaps(game):
    """For generators that predate apply(): just the sound-gap pass (same LUDIO_NO_SOUND_GAPS switch)."""
    if os.environ.get("LUDIO_NO_SOUND_GAPS"):
        return game
    report = []
    sound_gaps(game, report)
    for line in report:
        print("  [review_patterns]", line)
    return game


def apply(game, opts):
    """opts: {"cadence": 3 | "players", "sound_first": True, "hover": True, "vertical": True}
    American spelling is applied to every game, whatever the opts."""
    report = []
    # No in-game tutorials since 2026-11-26 (Quick Rules replace them). Generators still build
    # the old tutorial vote/groups; strip them here so a rebuild never puts them back on prod.
    import sys as _sys
    _sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "remove_tutorials"))
    import remove_tutorials as _rt
    game, _tut = _rt.transform(game)
    if _tut["removed"]:
        report.append("tutorial removed: %d item(s)" % len(_tut["removed"]))
    n = [0]
    game = americanize(game, n)
    safe_sounds(game, report)
    bots_awake(game, report)
    if n[0]:
        report.append("american spelling: %d words" % n[0])
    if opts.get("cadence"):
        cadence(game, opts["cadence"], report, force_if=opts.get("cadence_force_if"))
    if opts.get("sound_first"):
        sound_first(game, report)
    if opts.get("hover"):
        hover(game, report)
    if opts.get("vertical"):
        vertical(game, report)
    if opts.get("timers"):
        timers(game, opts["timers"], report)
    if opts.get("bots"):
        bots(game, opts["bots"], report)
    if opts.get("sounds_on_empty"):
        safe_sounds(game, report, ok={"emptyAction"})
    # on for every game (Ankit 2026-10-02); LUDIO_NO_SOUND_GAPS=1 rebuilds without it, to diff a build against
    # what is live before the pass is applied
    if opts.get("sound_gaps", True) and not os.environ.get("LUDIO_NO_SOUND_GAPS"):
        sound_gaps(game, report)
    # once more at the end: bot contexts and other copy added above are American-spelled too
    game = americanize(game)
    for line in report:
        print("  [review_patterns]", line)
    return game
