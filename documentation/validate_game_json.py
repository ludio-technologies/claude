#!/usr/bin/env python3
"""
Ludio game JSON validator.
Usage:  python3 validate_game_json.py path/to/game.json
        python3 validate_game_json.py path/to/game.json --strict   # also warn on optional-param mismatches
"""

import json, sys, os, re
from typing import Any, Dict, List, Tuple, Optional

# ─── Selector registry ────────────────────────────────────────────────────────
# Keys per entry:
#   "zero"           → no params expected at all
#   "params"         → required param names (exact match enforced)
#   "optional"       → param names that are valid but not required
#   "variadic"       → any param names are OK (e.g. add, logicalAND, createList)
#   "variadic_extra" → "params" are required; anything else is also allowed (e.g. formatString)
#   "zero_or_optional" → may be called with zero params OR with the listed optional params

SELECTORS: Dict[str, dict] = {
    # ── Math ──────────────────────────────────────────────────────────────────
    "add":                  {"variadic": True},
    "multiply":             {"variadic": True},
    "integerDivide":        {"params": ["arg1", "arg2"]},
    "divide":               {"params": ["arg1", "arg2"]},
    "remainder":            {"params": ["arg1", "arg2"]},
    "subtract":             {"params": ["arg1", "arg2"]},
    "floor":                {"params": ["arg"]},
    "inc":                  {"params": ["arg"]},
    "dec":                  {"params": ["arg"]},
    "abs":                  {"params": ["arg"]},
    "round":                {"params": ["arg"]},
    "negate":               {"params": ["arg"]},

    # ── Logical ───────────────────────────────────────────────────────────────
    "logicalOR":            {"variadic": True},
    "logicalAND":           {"variadic": True},
    "logicalNOT":           {"params": ["arg"]},

    # ── Comparisons ───────────────────────────────────────────────────────────
    "greaterThan":          {"params": ["arg1", "arg2"]},
    "greaterThanOrEqual":   {"params": ["arg1", "arg2"]},
    "lessThan":             {"params": ["arg1", "arg2"]},
    "lessThanOrEqual":      {"params": ["arg1", "arg2"]},
    "equals":               {"params": ["arg1", "arg2"]},
    "notEqual":             {"params": ["arg1", "arg2"]},

    # ── List ──────────────────────────────────────────────────────────────────
    "listLength":           {"params": ["list"]},
    "concat":               {"variadic": True},
    "append":               {"params": ["list", "element"]},
    "intersect":            {"params": ["list1", "list2"]},
    "listsSubtract":        {"params": ["list1", "list2"]},
    "trueSubtract":         {"params": ["list1", "list2"]},
    "contains":             {"params": ["list", "element"]},
    "indexOf":              {"params": ["list", "element"]},
    "shuffleList":          {"params": ["list"]},
    "selectElement":        {"params": ["list", "index"]},
    "removeElement":        {"params": ["list", "index"]},
    "sublist":              {"params": ["list"], "optional": ["start", "end"]},
    "listByDictionary":     {"params": ["list", "dict"]},
    "createList":           {"variadic": True},
    "maxIndex":             {"params": ["list"]},
    "minIndex":             {"params": ["list"]},
    "createItemList":       {"params": ["length", "item"]},
    "unique":               {"params": ["list"]},
    "minValue":             {"params": ["list"]},
    "maxValue":             {"params": ["list"]},
    "sumAllElementsList":   {"params": ["list"]},
    "reverseList":          {"params": ["list"]},

    # ── Random ────────────────────────────────────────────────────────────────
    "randomNumber":         {"params": ["max"], "optional": ["min"]},
    "randomElement":        {"params": ["list"]},
    "randomElementsList":   {"params": ["list", "length"]},

    # ── String ────────────────────────────────────────────────────────────────
    # formatString: "format" is required; arg1, arg2, … can have any names
    "formatString":         {"params": ["format"], "variadic_extra": True},
    "listToString":         {"params": ["list"], "optional": ["readable", "delimiter"]},
    # toString stringifies a single value. The param is "value" — the Basic Selectors
    # doc writes the signature as `toString({ any: string })`, but that is a doc bug;
    # "value" is what Categorical (live on prod and staging) passes and what we
    # standardise on here.
    "toString":             {"params": ["value"]},
    "toLowerCase":          {"params": ["text"]},
    "toUpperCase":          {"params": ["text"]},
    "stringLength":         {"params": ["text"]},
    "substring":            {"params": ["text", "start", "end"]},
    "stringToList":         {"params": ["text"]},
    "stringToInt":          {"params": ["text"]},
    "isRealEnglishWord":    {"params": ["text"]},

    # ── Conditional ───────────────────────────────────────────────────────────
    "ifElse":               {"params": ["condition", "thenValue", "elseValue"]},

    # ── Object ────────────────────────────────────────────────────────────────
    "getObjectField":       {"params": ["obj", "field"], "optional": ["defaultValue"]},
    "getObjectFieldList":   {"params": ["list", "field"], "optional": ["defaultValue"]},
    "getObjectKeys":        {"params": ["obj"]},
    "getObjectValues":      {"params": ["obj"]},
    "createDict":           {"params": ["keys", "values"]},

    # ── Other ─────────────────────────────────────────────────────────────────
    "polynomial":           {"params": ["value", "coefficients"]},

    # ── Common state ──────────────────────────────────────────────────────────
    "allPlayers":           {"zero": True},
    "allPlayersByOrder":    {"zero": True},
    "allConnectedUsers":    {"zero": True},
    "allSpectators":        {"zero": True},
    "allRobotPlayers":      {"zero": True},
    "getPlayerNameById":    {"params": ["id"]},

    # ── Skip-condition special selectors ──────────────────────────────────────
    "isPrevActionGroupSkipped": {"zero": True},
    "isPrevActionGroupDone":    {"zero": True},
    "isPrevActionSkipped":      {"zero": True},
    "isPrevActionDone":         {"zero": True},

    # ── Votes module ──────────────────────────────────────────────────────────
    "isTargetGotMajority":  {"params": ["voteResult", "target"]},
    "getVotersByAnswer":    {"params": ["voteResult", "answer"]},
    "getPlayerVoice":       {"params": ["voteResult", "playerId"]},

    # ── Teams & Roles ─────────────────────────────────────────────────────────
    "getTeamNameByPlayerId":    {"params": ["playerId"]},
    "getRoleNameByPlayerId":    {"params": ["playerId"]},
    "getPlayersFromTeam":       {"params": ["teamId"]},
    "getRoleName":              {"params": ["roleId"]},
    "getPlayersByRole":         {"params": ["role"]},
    "getPlayerByRole":          {"params": ["role"]},
    "getPlayersRoles":          {"params": ["players"]},
    "getPlayersTeams":          {"params": ["players"]},
    "getCardNames":             {"optional": ["ids"], "zero_or_optional": True},
    "getAllRolesIdsExpandedByFrequency": {"zero": True},
    "getTrueRoles":             {"zero": True},
    "switchTrueRoles":          {"params": ["trueRoles", "from", "to"]},
    "isTrueRoleInGame":         {"params": ["trueRoles", "role"]},
    "getNonEmptyTeamsIds":      {"zero": True},
    "getFewestPlayersTeam":     {"zero": True},
    "getMostPlayersTeam":       {"zero": True},

    # ── Player Score module ───────────────────────────────────────────────────
    "getPlayersByScore":        {"optional": ["min", "max"], "zero_or_optional": True},
    "getPlayerScore":           {"params": ["playerId"]},
    "getPlayersWithMinScore":   {"optional": ["players"], "zero_or_optional": True},
    "getPlayersWithMaxScore":   {"optional": ["players"], "zero_or_optional": True},
    "getMaxCurrentScore":       {"zero": True},
    "getMinCurrentScore":       {"zero": True},

    # ── Dead Player module ────────────────────────────────────────────────────
    "allLivePlayers":           {"zero": True},
    "getAllPlayersExcept":       {"params": ["players"], "optional": ["additionalPlayers"]},

    # ── Cards module ──────────────────────────────────────────────────────────
    "fetchHandField":           {"params": ["playerId", "field"]},
    "getCardField":             {"params": ["cardId", "field"]},
    "fetchDeckField":           {"params": ["deck", "field"]},
    # Same idea as fetchDeckField/fetchHandField but over a list of card objects
    # you already hold — in practice 'inputCards' inside an action's preHandler.
    "fetchCardsField":          {"params": ["cards", "field"]},
    "getCardsIdsByType":        {"params": ["type"]},
    "getPlayerByCardName":      {"params": ["name"]},
    "getTrickWinner":           {"zero": True},
    "getCardsScore":            {"optional": ["deck", "hand"], "zero_or_optional": True},
    "playerHand":               {"params": ["playerId"]},
    "getDeckCards":             {"params": ["deck"]},
    "getDeckLabel":             {"params": ["deck"]},
    "getHandCardsIdsByName":    {"params": ["playerId", "name"]},
    "getFugitivePlayableCards": {"params": ["playerId", "highestCard"], "optional": ["isFirstTurn"]},
    "getNoThanksCardsScore":    {"optional": ["deck", "hand"], "zero_or_optional": True},
    "getLlamaPartyCardsScore":  {"params": ["hand"]},

    # ── Grids module ──────────────────────────────────────────────────────────
    "getCodenamesWinner":       {"zero": True},

    # ── Cache selectors ───────────────────────────────────────────────────────
    "isCachedObjectContainsField":  {"params": ["objectName", "fieldName"]},
    "selectRandomPuzzgridId":       {"zero": True},
    "getCachedValue":               {"params": ["name"]},
    "getCachedObjectValue":         {"params": ["objectName", "value"], "optional": ["defaultValue"]},
    "setCachedObjectFieldValue":    {"params": ["objectName", "fieldName", "value"]},
    "setCachedObjectFieldsValues":  {"params": ["objectName", "fieldsNames", "values"]},
    "incObjectFieldValue":          {"params": ["objectName", "ids"]},
    "decObjectFieldValue":          {"params": ["objectName", "ids"]},
    "getHostPlayerId":              {"zero": True},
    # Guess chat (dev "Drawing chat" ecfa904d, 2026-12-02). getWordList(name) returns a
    # server-side word list by name ("guess-chat-en", "guess-chat-movies", ...); the list
    # name usually comes from a strings variant. getScoreTable() returns the score
    # table as notification text (the postGame results card).
    "getWordList":                  {"params": ["name"]},
    "getScoreTable":                {"zero": True},
    "allHumanPlayers":              {"zero": True},
    "allUsers":                     {"zero": True},
    "getObjectKeysWithPositiveValue": {"params": ["data"]},
    "getPlayerNamesByIds":          {"params": ["ids"]},
    "getRemainingTimer":            {"params": ["timerId"]},
    "nextPlayer":                   {"params": ["playersList", "playerId"]},
    "prevPlayer":                   {"params": ["playersList", "playerId"]},

    # ── Mafia-specific ────────────────────────────────────────────────────────
    "livePlayersFromTeam":          {"params": ["teamId"]},
    "isAllTeamAlive":               {"params": ["teamName"]},
    "isNotRoleInGame":              {"params": ["role"]},
    "isVigilanteSkip":              {"params": ["prevChoice"]},
    "questFailsNumber":             {"params": ["voteResult", "playerId"]},
    "prepareVigilanteChoiceAnnounce":   {"params": ["ids"]},
    "prepareParityCopChoiceAnnounce":   {"params": ["currentChoice"], "optional": ["prevChoice"]},
    "prepareAccuserNotification":       {"params": ["accuser", "nominee"]},
    "prepareDeathVoteQuestion":         {"params": ["player"]},
    "prepareDeathVoteResultAnnounce":   {"params": ["player", "voteId"]},
    "prepareWerewolvesRevealAnnounce":  {"zero": True},
    "prepareSeerChoiceAnnounce":        {"params": ["ids"]},
    "prepareEndGameAnnounce":           {"params": ["ids", "trueRoles"]},
    "isWerewolvesWin":                  {"params": ["ids", "trueRoles"]},
    "isTannerWins":                     {"params": ["ids", "trueRoles"]},
    "isVillagersWins":                  {"params": ["ids", "trueRoles"]},

    # ── Galaxy Brain game-specific ────────────────────────────────────────────
    "getGalaxyBrainThinkerRoundScore":  {"params": ["thinker", "judgeChoices", "thinkersChoices"]},
    "getGalaxyBrainJudgeRoundScore":    {"params": ["judgeChoices", "thinkersChoices"]},
}

# ─── Action registry ─────────────────────────────────────────────────────────
# "required": fields that MUST appear somewhere in preset/cached/computed
# "one_of":   lists of fields where at least one from each list must be present

ACTIONS: Dict[str, dict] = {
    # ── Core ──────────────────────────────────────────────────────────────────
    "emptyAction":              {"required": []},
    "createNotification":       {"required": ["to"], "one_of": [["text", "header"]]},
    "createConfirmation":       {"required": ["actors", "text", "passCriterion"]},
    "highlightPlayers":         {"required": ["listOfPlayers", "color"]},
    "removeHighlight":          {"required": ["id"]},
    "removeAllHighlights":      {"required": []},
    "mutePlayers":              {"required": ["players"]},
    "unmutePlayers":            {"required": ["players"]},
    "restoreMuteStatus":        {"required": []},
    "changeLayout":             {"required": ["type"]},
    "setImagesRow":             {"required": ["images"]},
    "changeImageInRow":         {"required": ["index", "image"]},
    "changeBackground":         {"required": ["image"]},
    "createConversationGroup":  {"required": ["members"], "recommended": ["indicator"]},
    "destroyConversationGroup": {"required": ["id"]},
    "destroyConversationGroups":{"required": []},
    "createPuzzgrid":           {"required": ["actors"]},  # optional showCursors: see CURSOR_ACTIONS
    "animateBox":               {"required": ["userIds", "animation"]},
    "removeWidget":             {"required": ["id"]},
    "restoreWidget":            {"required": ["id"]},
    "createMessage":            {"required": ["text", "sender"]},
    "createInput":              {"required": ["title", "type", "question", "terminationCondition", "scope", "actors"]},
    # createKeyboard: a createInput that draws Ludio's on-screen keyboard NEXT TO the
    # central widget, so the board stays visible while players type (Wordle/Hangman-style
    # guessing). Same core fields and the same result shape as createInput —
    # lastActionResult is {playerId: answer}, read with getObjectValues. Extras: per-key
    # colouring (backgroundColorMapping), clickable/unclickable keys, minLetters/maxLetters,
    # and `viewers` (players who see the keyboard read-only). Full field list in
    # KEYBOARD_FIELDS; per-field checks in _check_create_keyboard. Reference setups on
    # staging: "Keyboard Demo" c9fbaa8a (every field, one step each), "Is it a Word?
    # Keyboard" a0765213, "Knockout Keyboard" dafcc2b7.
    "createKeyboard":           {"required": ["title", "type", "question", "terminationCondition", "scope", "actors"]},
    # teamsAndRoles module — see Ludio engine docs (1WUwKK6gqSOB_Rl1GNJs84aRtjwbImTVPUuA8L1-S_wA).
    # NOTE: there is NO `hideFakeRole` action. Use `hideRole` to un-show whatever
    # role (real OR fake) was previously shown to `to:` players for `from:` players.
    "showTeam":                 {"required": ["from", "to"]},
    "showRole":                 {"required": ["from", "to"]},
    "showFakeTeam":             {"required": ["from", "to", "teamId"]},
    "showTrueRoles":            {"required": ["from", "trueRoles"]},
    "showFakeRole":             {"required": ["from", "to", "roleId"]},
    "hideRole":                 {"required": ["from", "to"]},
    "showAllPlayersHands":      {"required": []},
    "hideAllPlayersHands":      {"required": []},
    "showPlayersHands":         {"required": ["userIds"]},
    "hidePlayersHands":         {"required": ["userIds"]},
    "hideInvisiblePlayers":     {"required": ["hide"]},
    "createTeamsConversationGroups": {"required": []},
    "muteTeam":                 {"required": ["team"]},
    "setRole":                  {"required": ["roleId", "playerId"]},
    "orderByTeam":              {"required": []},
    "drawArrows":               {"required": ["arrows"]},
    "setGameEndSound":          {"required": ["sound"]},
    "roleConfirmation":         {"required": []},
    "createMissionHistory":     {"required": ["type", "title", "players"]},
    "updateMissionHistory":     {"required": []},
    "createAdvertisement":      {"required": ["header", "text"]},
    # createDrawing 'tools' = which whiteboard implements players get (see DRAWING_TOOLS).
    # Optional; omit it to leave the whiteboard's default toolset alone.
    "createDrawing":            {"required": ["actors", "question", "terminationCondition"],
                                 "optional": ["duration", "capture", "private", "vertical",
                                              "colors", "defaultImage", "tools", "advanced",
                                              "sounds.waitForSoundEnd", "sounds.list", "playList.1"]},
    # ── Guess chat: skribbl-style draw-and-guess (dev "Drawing chat" ecfa904d) ──
    # openGuessChat opens the guess chat `chatId` (blueprint: "round"). Once in
    # beforeLoopActions with `keyboard` (a language code, "en", from strings), then
    # at the start of each turn with `nextDrawer` = the drawer.
    # createGuessChat runs one guesser's chat for the turn: `actor` (one guesser, via
    # spaIndex in a smart-parallel block, qnt = number of guessers), `answer`
    # (secret word), `drawer`, `question`, same `chatId`. Tuning dicts (all optional):
    # duration, resultDuration, hint {every,max,keepHidden}, scoring {guesser{...},
    # drawer{share,perGuess}, roundTo}, closeGuess {minLength,maxDistance}, bots
    # {guessChance,intervalSec,startDelaySec}, botWords (decoy guesses),
    # drawerLeftTimeout. Result: lastActionResult.actor / .points / .drawerPoints.
    "openGuessChat":            {"required": ["chatId"], "optional": ["keyboard", "nextDrawer"]},
    "createGuessChat":          {"required": ["chatId", "actor", "answer", "drawer"],
                                 "optional": ["question", "duration", "resultDuration", "hint",
                                              "scoring", "closeGuess", "bots", "botWords",
                                              "drawerLeftTimeout"]},
    "startClip":                {"required": ["title"]},
    "endClip":                  {"required": []},
    # Captures the central widget and files the image under `title`. The uploaded
    # image lands in `lastActionResult.cloudinaryUrl` — feed that straight into the
    # next action (see createMoment.mediaUrl).
    "takeWidgetScreenshot":     {"required": ["title"]},
    # Saves a moment of the current game to the Moments feed (devs, 2026-12-02;
    # shown only after the game ends). `description` = the moment's text.
    # `withScreenshot: true` = a screenshot of the game screen with every face
    # hidden (moment not saved if the screenshot fails). `mediaUrl` = an image the
    # game already has (drawing, album); ignored when withScreenshot is true.
    # `visibility` = "public" | "players_only" (default: public for public-lobby
    # calls, else players_only). list1/list2 are NO LONGER USED. Never pass a
    # takeWidgetScreenshot result as mediaUrl: it shows players' faces.
    "createMoment":             {"required": ["description"],
                                 "optional": ["withScreenshot", "mediaUrl", "visibility"]},
    "createOneWordClue":        {"required": ["actor", "duration", "restrictedWords"]},

    # ── Votes module ──────────────────────────────────────────────────────────
    "createVote":       {"required": ["title", "type", "question", "terminationCondition", "actors", "showResultInRealTime"]},
    "createMixVote":    {"required": ["title", "question", "terminationCondition", "actors",
                                      "showResultInRealTime", "point.targets", "poll.targets"]},
    "getTriviaQuestions": {"required": ["qnt"]},
    # createCardVote: like createVote, but overlays the vote on the central CARD widget
    # so the board stays VISIBLE while `actors` vote AT other players (clicking cameras).
    # Replaces the old workarounds: selectCentralWidgetDeck-as-player-proxy, and
    # removeWidget → createVote → restoreWidget. Notes:
    #   • No `type` field — it is inherently a point/at-players vote.
    #   • `targets` = the votable player IDs (e.g. players − [currentPlayer]).
    #   • Requires the central widget to exist/be visible (enforced in _check_widget_visibility).
    #   • Result: read like a createVote — `getCachedValue("lastActionResult.voteResult")`
    #     is the list of chosen players (`.voteResult.0` for a single actor). BUT if a
    #     `postHandler` is set, `lastActionResult` IS that list directly (no `.voteResult`) —
    #     enforced by the postHandler check below.
    "createCardVote":   {"required": ["actors", "targets", "question", "terminationCondition"],
                         "optional": ["duration", "answersQuantity", "allowFewerAnswers",
                                      "allowSkipping", "allowRevoting", "oneClick", "vertical",
                                      "title", "showResultInRealTime", "showResultDuration",
                                      "showResult", "playList.1", "sounds.waitForSoundEnd",
                                      "sounds.list", "backgroundColor", "textColor", "borderColor"]},

    # ── Score module ──────────────────────────────────────────────────────────
    "showScore":        {"required": ["from", "to"]},
    "updateScore":      {"required": ["scores"]},
    "removeScore":      {"required": []},
    "orderByScore":     {"required": []},

    # ── Dead Player module ────────────────────────────────────────────────────
    "killPlayer":       {"required": ["userId"]},
    "killPlayers":      {"required": ["users"]},
    "makeAllPlayersAlive": {"required": []},
    "createIndividualConversationGroups": {"required": []},

    # ── Cards module ──────────────────────────────────────────────────────────
    "createDeck":               {"required": ["name", "set"]},
    "createPublicDeck":         {"required": ["type"]},
    "createPlayersDecks":       {"required": ["players"]},
    "createCustomDeck":         {"required": ["name"]},  # public:true enforced by _check_custom_deck_public
    "shuffleDeck":              {"required": ["deck"]},
    "dealDeck":                 {"required": ["targets", "deck"]},
    "playCards":                {"required": ["actor", "target", "notification"]},
    "moveCards":                {"required": ["type", "from", "to"]},
    "recallCards":              {"required": ["targets", "deck"]},
    "discard":                  {"required": ["targets", "deck", "cards"]},
    "sortDeck":                 {"required": ["deck", "sortBy"]},
    "showHand":                 {"required": ["from", "to"]},
    "createGenericCardWidget":  {"required": ["dimensions", "decks"]},
    "createVideoboxDecks":      {"required": ["players"]},
    "selectCentralWidgetDeck":  {"required": ["actors"]},  # optional deckBorderColor: see _looks_like_color
    "flipOverTopCard":          {"required": ["deck"]},
    "createCard":               {"required": ["deck"]},
    "createTextCards":          {"required": ["deck", "cardText"]},
    "setDeckInspectors":        {"required": ["deck", "inspectors"]},
    "setInspectDeck":           {"required": ["deck", "inspectDeck"]},
    "setDeckLabels":            {"required": ["decks", "labels"]},
    "setDeckLabel":             {"required": ["deck", "label"]},
    "highlightDecks":           {"required": ["decks", "color"]},
    "removeHighlightDecks":     {"required": ["decks"]},
    "removeAllHighlightDecks":  {"required": []},
    "takeFivePlaceCards":       {"required": []},
    "noThanksPlaceCards":       {"required": []},
    "setCardsPile":             {"required": ["name"]},
    "setLabelInspectors":       {"required": []},

    # ── Mafia application ─────────────────────────────────────────────────────
    "setDay":   {"required": []},
    "setNight": {"required": []},

    # ── Codenames application (Pitfall / Speedfall retheme) ───────────────────
    # Engine actions for the Codenames-style word-grid game. No deep spec here;
    # registered with their essential required params so they aren't reported as
    # "Unknown action key". (Confirmed against prod Pitfall/Speedfall.)
    "createCodenames": {"required": ["words"]},   # words = the word-grid source
    "setMasterClue":   {"required": ["team"]},    # which team's spymaster clues; result: MASTER_CLUE_RESULT_FIELDS
    "teamTurn":        {"required": ["team"]},    # whose team's turn it is; optional showCursors/cursorActors/cursorColor

    # ── Quests / levels (devs, 2026-12-02) ────────────────────────────────────
    # createEvent records one row per real player (bots and DEMO setups skipped):
    # `name` is the exact text shown in quest/level requirements (match the admin
    # Quest/Level spelling, case-insensitive), `players` a player ID or list. It
    # only counts if the game finishes normally. Empty name / no real players =
    # silent no-op. Pitfall: "Be a Guide in Pitfall" x2 (red_/blue_codemaster via
    # getPlayersByRole) right after the guides' showRole. See _check_create_event.
    "createEvent":     {"required": ["name", "players"]},
}

VALID_PARAM_TYPES = {"preset", "cached", "computed"}

# Selectors whose result is a list (used by the cache-type pre-pass and the
# list-expecting-field check).
#
# Membership below the "basic" group is taken from the engine's "Advanced Selectors"
# doc (1ppEuY6xYExdtyr7tl1iXg9BuXjMGKKbIjYk9-MaW_f8), which gives each selector a
# TypeScript signature — everything declared `=> string[]` or "array of card objects"
# belongs here, everything declared `=> string | number | boolean` does not.
_LIST_RETURNING_SELECTORS = {
    # ── Basic / list manipulation ─────────────────────────────────────────────
    "createList", "append", "listsSubtract", "trueSubtract", "intersect",
    "shuffleList", "sublist", "concat", "randomElementsList", "removeElement",
    "listByDictionary", "createItemList", "unique", "reverseList", "stringToList",
    "getObjectValues", "getObjectKeys", "getObjectFieldList",
    "getObjectKeysWithPositiveValue",
    "getWordList",         # a named server-side word list (guess chat)

    # ── Common state ──────────────────────────────────────────────────────────
    "allPlayers", "allPlayersByOrder", "allConnectedUsers", "allSpectators",
    "allUsers", "allHumanPlayers", "allRobotPlayers", "getPlayerNamesByIds",

    # ── votes ─────────────────────────────────────────────────────────────────
    "getVotersByAnswer",   # player ids who picked a given answer/target
    "getPlayerVoice",      # how one player voted — always an array of strings

    # ── teamsAndRoles ─────────────────────────────────────────────────────────
    "getPlayersFromTeam", "getPlayersByRole",
    "getPlayersRoles",     # maps player ids → role ids
    "getPlayersTeams",     # maps player ids → team ids
    "getCardNames",
    "getAllRolesIdsExpandedByFrequency",
    "getNonEmptyTeamsIds",

    # ── playerScore ───────────────────────────────────────────────────────────
    # NB: the singular/aggregate cousins (getPlayerScore, getMaxCurrentScore,
    # getMinCurrentScore) return numbers and are deliberately NOT here.
    "getPlayersByScore", "getPlayersWithMinScore", "getPlayersWithMaxScore",

    # ── deadPlayer ────────────────────────────────────────────────────────────
    "allLivePlayers", "getAllPlayersExcept",

    # ── cards ─────────────────────────────────────────────────────────────────
    "getDeckCards",        # array of card objects
    "fetchDeckField",      # array of card objects
    "playerHand",          # array of card objects
    "fetchHandField",      # one field pulled from each card in a private hand
    "getCardsIdsByType",
    "getFugitivePlayableCards",
    # Pulls one field off each card in a list of card OBJECTS. The list-shaped
    # cousin of fetchDeckField/fetchHandField, and the way a preHandler reads
    # the ranks (or names, or types) of the cards a player has just selected.
    "fetchCardsField",
    # Returns the list of card IDs in a player's hand matching a card name.
    # Its whole purpose is to hand those IDs to getCardField (see _check_get_card_field_scope).
    "getHandCardsIdsByName",

    # ── mafia ─────────────────────────────────────────────────────────────────
    "livePlayersFromTeam",
}

# Selectors whose result is a single (non-list) value — string / number / boolean /
# card / object. Sourced from the same two engine docs as the list set above:
# "Basic Selectors" (1uUZbyE7sG1Kj9hbv_76Ju0iMlOvKKjnPKPM67LkwyOY) and
# "Advanced Selectors" (1ppEuY6xYExdtyr7tl1iXg9BuXjMGKKbIjYk9-MaW_f8).
#
# Two groups of selectors belong in NEITHER set, so they classify as 'unknown':
#
#   1. Polymorphic (`=> any`) — the shape depends on the argument, and several
#      checks special-case them: ifElse, getCachedValue, getCachedObjectValue,
#      getObjectField (returns dict[field], so it is whatever that field holds),
#      incObjectFieldValue, decObjectFieldValue.
#   2. Dict-returning — in these docs `Record<K, V>` means a dict ({"key": value}),
#      which is neither a list nor a scalar: createDict (zips a list of string keys
#      with a list of values), setCachedObjectFieldValue, setCachedObjectFieldsValues,
#      and getTrueRoles / switchTrueRoles (=> TrueRoles).
#
# Do not "fix" these by adding them to a set — 'unknown' is the correct answer, and
# the sole cache-shape consumer only acts on an explicit 'scalar'.
_SCALAR_RETURNING_SELECTORS = {
    # ── Math ──────────────────────────────────────────────────────────────────
    "abs", "add", "subtract", "multiply", "integerDivide", "divide", "remainder",
    "inc", "dec", "floor", "round", "negate", "polynomial",
    "getScoreTable",       # the score table as display text

    # ── Logical / comparisons ─────────────────────────────────────────────────
    "equals", "notEqual", "lessThan", "lessThanOrEqual", "greaterThan",
    "greaterThanOrEqual", "logicalAND", "logicalOR", "logicalNOT", "contains",

    # ── List → single value ───────────────────────────────────────────────────
    "listLength", "indexOf", "minValue", "maxValue", "maxIndex", "minIndex",
    "sumAllElementsList", "selectElement", "randomElement", "randomNumber",

    # ── Strings ───────────────────────────────────────────────────────────────
    "formatString", "listToString", "toString", "toLowerCase", "toUpperCase",
    "substring", "stringLength", "stringToInt", "isRealEnglishWord",

    # ── Common state ──────────────────────────────────────────────────────────
    "getHostPlayerId", "getPlayerNameById", "getRemainingTimer",
    "nextPlayer", "prevPlayer", "selectRandomPuzzgridId",

    # ── Objects / cache ───────────────────────────────────────────────────────
    "isCachedObjectContainsField",

    # ── teamsAndRoles ─────────────────────────────────────────────────────────
    "getTeamNameByPlayerId", "getRoleNameByPlayerId", "getRoleName",
    "getPlayerByRole", "getFewestPlayersTeam", "getMostPlayersTeam",
    "isTrueRoleInGame",

    # ── playerScore ───────────────────────────────────────────────────────────
    "getPlayerScore", "getMaxCurrentScore", "getMinCurrentScore",

    # ── cards ─────────────────────────────────────────────────────────────────
    "getCardField", "getPlayerByCardName", "getTrickWinner", "getCardsScore",
    "getDeckLabel", "getNoThanksCardsScore", "getLlamaPartyCardsScore",
    "getGalaxyBrainThinkerRoundScore", "getGalaxyBrainJudgeRoundScore",

    # ── grids ─────────────────────────────────────────────────────────────────
    "getCodenamesWinner",

    # ── votes / mafia ─────────────────────────────────────────────────────────
    "isTargetGotMajority", "isAllTeamAlive", "isNotRoleInGame", "isVigilanteSkip",
    "questFailsNumber",

    # ── skipCondition specials (all boolean) ──────────────────────────────────
    "isPrevActionGroupSkipped", "isPrevActionGroupDone",
    "isPrevActionSkipped", "isPrevActionDone",

    # ── Notification-text builders (all return a string) ──────────────────────
    "prepareVigilanteChoiceAnnounce", "prepareParityCopChoiceAnnounce",
    "prepareAccuserNotification", "prepareDeathVoteQuestion",
    "prepareDeathVoteResultAnnounce", "prepareWerewolvesRevealAnnounce",
    "prepareSeerChoiceAnnounce", "prepareEndGameAnnounce",

    # ── winCondition specials (all boolean) ───────────────────────────────────
    "isWerewolvesWin", "isTannerWins", "isVillagersWins",
}

# Ludio variables always available in cache without explicit saveValueInCache
BUILTIN_CACHE_VARS = {
    "gameLoopIndex",     # current game-loop iteration index (0-based)
    "lastActionResult",  # result object from the previous action (.voteResult, .selectedDecks, etc.)
    "repeatIndex",       # current index inside a repeat{} block
    "spaIndex",          # current index inside a parallel{} block (smart type)
    "loopIndex",         # current index inside a square-brackets [] sub-loop in gameLoop
    "oldPlayer",          # injected in turnPlayerToSpectatorActions (the departing player)
    "waitingSpectator",   # injected in turnSpectatorToPlayerActions (the arriving spectator)
                          # games often immediately rename it: saveValueInCache [{name:"newPlayer",...}]
    "lastActionId",       # ID of the last action executed (engine-provided)
    "inputCards",        # injected inside an action's preHandler: the card objects
                         # the player has selected but NOT yet played. The whole
                         # point of a preHandler is to judge them before they move,
                         # so it exists only in that scope.
    # NOTE: "winner" is NOT a global built-in. It is set by the win-condition mechanism
    # (the winning key name from winCondition, or the winners list from playersWinCondition)
    # and is only accessible inside postGameActions. It is handled specially in _check_cached_ref.
}

# Keys excluded when comparing actions against the emeralds.json reference template
COSMETIC_KEYS = {"backgroundColor", "borderColor", "textColor"}

# Every whiteboard tool createDrawing's optional 'tools' list accepts. The list is
# a whitelist: pass it and players get exactly these implements, omit it and the
# whiteboard keeps its default toolset. Source of truth is the staging game
# "Drawing with tools" (ptr.ludio.gg setup 707afdd8-51c9-40e2-804e-61824bb04c31),
# which enumerates the full set; no other game on either host uses the param yet.
# The 'Fill' variants are the filled-shape counterparts of their outline versions.
# "fill" (engine spec, 2026-11-04) is a paint bucket: the actor picks a colour and
# clicks inside an enclosed area, and the area containing that point is filled
# (unlike circleFill/rectFill, which draw filled shapes). The engine's tool list is
# exactly these seven. Undo is NOT a tool (devs, 2026-11-04): an Undo button is always
# shown to the actors, removes only the actor's own last stroke/shape/fill, and is
# disabled when they have nothing to undo or the drawing is finished.
DRAWING_TOOLS = {"pen", "eraser", "circle", "circleFill", "rect", "rectFill", "fill"}

# createGenericCardWidget's optional 'compact' layout, per Ankit (2026-11-03): the
# decks butt together with no margin/padding and get square corners, and deck
# labels, counters and the eyeball icon only show on hover (web) or long-press
# (mobile/tablet). "all" applies it everywhere, "mobile_only" on phones only.
# Omit it for the normal spaced-out widget. First used by Lucky Letters on staging.
WIDGET_COMPACT_VALUES = {"all", "mobile_only"}

# selectCentralWidgetDeck's optional 'deckBorderColor' (Ankit 2026-11-03): the
# border colour of the selectable decks while the pick is open, as a colour name
# ("black") or hex code ("#000000"). Omit it for the engine's default border.
# First used by Palette (black, on the colour picks).
_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


# Live cursors (Ankit 2026-11-03): 'showCursors: true' shows the cursorActors' mouse
# cursors to everyone as they move them around the screen, in real time.
# 'cursorActors' is a list of player IDs; omitted, it is probably every player
# (unconfirmed). Only these actions support them: Pitfall's teamTurn (cursorActors =
# the guessing team, getPlayersByRole) and Nexus's createPuzzgrid (showCursors only).
# 'cursorColor' (devs, 2026-12-02) sits next to showCursors in the same payload and
# tints the cursors: a hex code, #RGB or #RRGGBB only (no colour names). On a teamTurn
# it should be that team's own colour (gameInitOptions.teams[].color), e.g. Pitfall
# red #D83232 / blue #4EC1D0. Live on Pitfall, Pitfall League, Speedfall + Pitfall DEMO.
CURSOR_ACTIONS = {"teamTurn", "createPuzzgrid"}
CURSOR_FIELDS = ("showCursors", "cursorActors", "cursorColor")
_CURSOR_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

# AI bots with reasoning models (2026-11-04). gameInitOptions.aiBotReasoning turns on
# a reasoning model's thinking at this effort; the staging "Pitfall · AI reasoning
# demo" (a2192668) runs anthropic/claude-opus-5.5 with "medium". The level names are
# OpenRouter's reasoning efforts - only "medium" is confirmed in a Ludio setup.
AI_BOT_REASONING_LEVELS = {"none", "minimal", "low", "medium", "high", "xhigh"}
AI_BOT_MODEL_KEYS = ("aiBotModel", "aiBotVisionModel")
# setMasterClue's lastActionResult. targetWords (the words the Guide meant) and
# reasoning (the bot's reasoning, as text) only come from an AI Guide, so read them
# with getObjectField + defaultValue; the demo uses [] and "no reasoning".
MASTER_CLUE_RESULT_FIELDS = {"team", "clue", "number", "targetWords", "reasoning"}
MASTER_CLUE_BOT_ONLY_FIELDS = {"targetWords", "reasoning"}


def _looks_like_color(v: Any) -> bool:
    """A hex code (#rgb, #rgba, #rrggbb, #rrggbbaa) or a plain CSS colour name."""
    return isinstance(v, str) and (bool(_HEX_COLOR_RE.match(v)) or (v.isalpha() and v.isascii()))

# createKeyboard payload fields. Source of truth is the staging "Keyboard Demo"
# (c9fbaa8a-e74b-46c2-9b3c-818df0538365), which exercises each one, plus the
# createInput fields it inherits. Prefixed families (aiBotContext.*, sounds.*,
# playList.*, options.*) are matched by prefix in _check_create_keyboard.
KEYBOARD_FIELDS = {
    # shared with createInput
    "title", "type", "question", "terminationCondition", "scope", "actors", "duration",
    "private", "vertical", "image", "defaultValue", "lowerCase", "options",
    "checkIfValid", "checkIfInvalid", "checkIfSingle", "overrideSpellCheck",
    "allowResubmit", "suppressHistory", "showResult", "revealResults",
    "backgroundColor", "borderColor", "textColor",
    # keyboard-only
    "viewers", "clickable", "unclickable", "backgroundColorMapping",
    "minLetters", "maxLetters", "skip",
}
# 'skip' (Ankit 2026-11-03): one non-alphanumeric character ("👊", "!") drawn as an
# extra white key at the right end of the top row, next to P. Pressing it submits
# that character as the answer - a normal string result - so one keyboard can offer
# "guess a letter" plus a second choice that can't be mistaken for a letter or digit
# (Knockout: 👊 = attempt a knockout). Omit it for no extra key.
# A single emoji may be several code points: variation selectors, skin tones and
# zero-width-joined parts are folded into the one character by _keyboard_skip_chars.
EMOJI_MODIFIERS = {"︎", "️"} | {chr(c) for c in range(0x1F3FB, 0x1F400)}
KEYBOARD_FIELD_PREFIXES = ("aiBotContext.", "sounds.", "playList.", "options.")
KEYBOARD_TYPES = {"text", "number"}
KEYBOARD_TERMINATIONS = {"get_all_values", "get_majority", "get_two_thirds", "time"}

# Free engine variables that must never appear as the target name of saveValueInCache.
# isActionLoop is excluded: setting it to false to break a loop IS a valid use.
FREE_VARS_NO_SAVE = {
    "repeatIndex", "spaIndex", "gameLoopIndex", "loopIndex",
    "oldPlayer", "waitingSpectator", "lastActionResult", "lastActionId",
}

# Fields of the optional top-level `winnersInfo` block. winCondition /
# playersWinCondition resolve the winner to a display STRING, which is fragile —
# it breaks if a player renames themselves mid-call. winnersInfo instead records
# the structured result: `userIds` is the actual list of player IDs on the winning
# team, which downstream Ludio features can rely on. `highScore` / `lowScore` are
# optional score telemetry (e.g. tracking a game's best score over time) and only
# belong in games whose scores are comparable ACROSS sessions — Rainbow Blackjack
# yes; most card games no, since players there play a variable number of rounds.
WINNERS_INFO_FIELDS = {"userIds", "highScore", "lowScore"}

# Canonical key ordering for action groups, actions, and the payload sub-object.
# Any keys not listed are ignored by the order check — only the relative ordering
# of LISTED keys is enforced (so 'nextGroupNonStop' on a group, for example, is
# allowed anywhere). Many older games predate this convention and will warn; we
# only fix these as we touch the files.
GROUP_FIELD_ORDER = [
    "name", "turnPlayersToSpectators", "turnSpectatorsToPlayers",
    "skipCondition", "repeat", "parallel", "checkWinCondition", "actions",
]
ACTION_FIELD_ORDER = ["key", "skipCondition", "payload", "postHandler", "saveValueInCache"]
PAYLOAD_SECTION_ORDER = ["preset", "cached", "computed"]

# Canonical value for any saveValueInCache entry named "host".
# The logic: if getHostPlayerId() is in the active players list, use them;
# otherwise fall back to players[0] (handles host-is-spectator edge case).
HOST_CACHE_VALUE = {
    "selector": "ifElse",
    "params": [
        {
            "name": "condition",
            "type": "computed",
            "value": {
                "selector": "contains",
                "params": [
                    {"name": "list",    "type": "cached",   "value": "players"},
                    {"name": "element", "type": "computed", "value": {"selector": "getHostPlayerId"}}
                ]
            }
        },
        {
            "name": "thenValue",
            "type": "computed",
            "value": {
                "selector": "createList",
                "params": [
                    {"name": "arg1", "type": "computed", "value": {"selector": "getHostPlayerId"}}
                ]
            }
        },
        {
            "name": "elseValue",
            "type": "computed",
            "value": {
                "selector": "createList",
                "params": [
                    {
                        "name": "arg1",
                        "type": "cached",
                        "value": "players.0"
                    }
                ]
            }
        }
    ]
}

# emeralds.json is used as the reference template for standard patterns
_EMERALDS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game_jsons', 'emeralds.json')


def _keyboard_skip_chars(s: str) -> int:
    """How many characters a player would see in a createKeyboard 'skip' value: each
    zero-width-joined part counts once, ignoring emoji modifiers ('👍🏽', '❤️' -> 1)."""
    parts = ["".join(c for c in p if c not in EMOJI_MODIFIERS) for p in s.split("‍")]
    if len(parts) > 1 and all(len(p) == 1 for p in parts):
        return 1
    return sum(len(p) for p in parts)


# ─── Validator ────────────────────────────────────────────────────────────────

class Validator:
    _emeralds_cache: Optional[dict] = None  # shared singleton across instances

    def __init__(self, data: Any):
        self.data = data
        self.errors:   List[Tuple[str, str]] = []
        self.warnings: List[Tuple[str, str]] = []
        self.cache_vars: set = set()

    def err(self, path: str, msg: str):
        self.errors.append((path, msg))

    def warn(self, path: str, msg: str):
        self.warnings.append((path, msg))

    def run(self) -> tuple:
        # If this looks like a cards JSON (script.name + cards array, no game loop),
        # run the cards-JSON checks instead of the game-JSON walk.
        if self._is_cards_json():
            self._check_cards_json()
            return self.errors, self.warnings

        # Pre-pass: collect every variable name ever written to cache so we can
        # validate cached references in the main walk.
        self.cache_vars = self._collect_cache_names(self.data) | BUILTIN_CACHE_VARS
        # Also treat names the engine loads into cache from gameInitOptions
        # BEFORE the game loop runs as valid cached references: configVariables
        # (host config step) and strings variants (the chosen variant's variables
        # are written to cache at game start). These never appear in a
        # saveValueInCache entry but are legitimate cached references.
        init_names, init_types = self._collect_gameinit_cache_names()
        self.cache_vars |= init_names
        # Pre-pass: classify each cache name as 'list' / 'scalar' / 'unknown'
        # by inspecting the right-hand side of each saveValueInCache entry.
        self.cache_types: dict = {}
        self._collect_cache_types(self.data, self.cache_types)
        for name, shape in init_types.items():
            if name in self.cache_types and self.cache_types[name] != shape:
                self.cache_types[name] = "unknown"
            else:
                self.cache_types.setdefault(name, shape)
        self._walk(self.data, "")
        self._check_toplevel_patterns()
        return self.errors, self.warnings

    def _is_cards_json(self) -> bool:
        """A cards JSON has top-level 'name' (string) + 'cards' (list) and lacks game-level
        fields like 'gameInitOptions' or 'gameLoop'."""
        if not isinstance(self.data, dict):
            return False
        if "gameInitOptions" in self.data or "gameLoop" in self.data:
            return False
        return (isinstance(self.data.get("name"), str)
                and isinstance(self.data.get("cards"), list))

    def _check_cards_json(self):
        """Validate a cards JSON (the script you POST to /api/deck).

        Required:
          - 'name': string (matches the createDeck.name in the sibling game JSON)
          - 'cards': list of objects, each with name + label + image
          - Each card 'label' is a single-line string (no '\\n' — multi-line labels render
            with the literal escape sequence visible)
          - 'sets' (if present): each value MUST be a dict mapping card_name → positive int
            frequency, NOT a list. The Ludio engine reads sets as freq dicts; passing a
            list of names creates a deck with zero copies of each card.
        """
        d = self.data

        # Required top-level fields.
        if not isinstance(d.get("name"), str) or not d["name"]:
            self.err("name", "Cards JSON requires a non-empty top-level 'name' string "
                             "(this is the script.name the engine matches against createDeck.name).")
        cards = d.get("cards")
        if not isinstance(cards, list) or not cards:
            self.err("cards", "Cards JSON requires a non-empty top-level 'cards' list.")
            return

        # Per-card checks.
        seen_names = set()
        REQUIRED_FIELDS = ("name", "label", "image")
        for i, card in enumerate(cards):
            cpath = f"cards[{i}]"
            if not isinstance(card, dict):
                self.err(cpath, f"Each card must be an object; got {type(card).__name__}.")
                continue
            for f in REQUIRED_FIELDS:
                v = card.get(f)
                if not isinstance(v, str) or not v:
                    self.err(f"{cpath}.{f}",
                             f"Missing/empty required card field {f!r}. Every card needs "
                             f"a non-empty 'name', 'label', and 'image'.")
            label = card.get("label")
            if isinstance(label, str) and "\n" in label:
                self.err(f"{cpath}.label",
                         f"Card label contains a newline ({label!r}). Labels render as a "
                         f"single line in the card widget; embed multi-line content via "
                         f"HTML <br> tags in the card image or via the action that displays "
                         f"the card, not via '\\n' in the label.")
            name = card.get("name")
            if isinstance(name, str):
                if name in seen_names:
                    self.err(f"{cpath}.name",
                             f"Duplicate card name {name!r}. Each card 'name' must be unique "
                             f"within the cards array; the engine uses 'name' as the card ID.")
                seen_names.add(name)

        # Sets format check.
        sets = d.get("sets")
        if sets is not None:
            if not isinstance(sets, dict):
                self.err("sets", "Top-level 'sets' must be a dict mapping set name → frequency dict.")
            else:
                for set_name, set_val in sets.items():
                    spath = f"sets.{set_name}"
                    if isinstance(set_val, list):
                        self.err(spath,
                                 "Set value is a LIST of card names — this is the most common "
                                 "cards-JSON bug. Sets must be DICTS mapping card_name → integer "
                                 "frequency (e.g. {\"red_1\": 1, \"red_2\": 1}). The engine reads "
                                 "the frequency to decide how many copies of each card to put into "
                                 "the deck; a list silently produces zero copies. See "
                                 "roundabout_cards.json for the canonical shape.")
                        continue
                    if not isinstance(set_val, dict):
                        self.err(spath,
                                 f"Set value must be a dict (card_name → int frequency); got "
                                 f"{type(set_val).__name__}.")
                        continue
                    for card_name, freq in set_val.items():
                        if not isinstance(card_name, str):
                            self.err(spath, f"Set key {card_name!r} must be a string (card name).")
                        elif card_name not in seen_names:
                            self.err(spath, f"Set references unknown card {card_name!r}.")
                        if not isinstance(freq, int) or freq < 1:
                            self.err(f"{spath}.{card_name}",
                                     f"Frequency must be a positive integer; got {freq!r}.")

    # ── Emeralds reference helpers ────────────────────────────────────────────

    @classmethod
    def _get_emeralds(cls) -> Optional[dict]:
        """Load emeralds.json once and cache it. Returns None if unavailable."""
        if cls._emeralds_cache is not None:
            return cls._emeralds_cache if cls._emeralds_cache else None
        try:
            with open(_EMERALDS_PATH) as f:
                cls._emeralds_cache = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            cls._emeralds_cache = {}  # empty dict sentinel — avoids retrying
        return cls._emeralds_cache if cls._emeralds_cache else None

    @staticmethod
    def _strip_cosmetic(obj: Any) -> Any:
        """Remove COSMETIC_KEYS deeply so color differences don't affect comparisons."""
        if isinstance(obj, dict):
            return {k: Validator._strip_cosmetic(v) for k, v in obj.items() if k not in COSMETIC_KEYS}
        if isinstance(obj, list):
            return [Validator._strip_cosmetic(i) for i in obj]
        return obj

    @staticmethod
    def _strip_tutorial_hoistable(payload: Any) -> Any:
        """Normalize a tutorial createMixVote payload for reference comparison.

        On top of stripping cosmetic colors, this neutralizes the two pieces of
        user-facing copy that games are now allowed to hoist into
        gameInitOptions.strings (see the strings/variants feature): the widget
        `title` and the `question` formatString's `format` template. Whether a
        game keeps them inline (preset/computed literals) or references a cached
        strings var, both forms reduce to the same skeleton here — so the
        MECHANICS of the tutorial vote are still compared verbatim against
        emeralds while the copy is free to be themed per variant."""
        p = Validator._strip_cosmetic(payload)
        if not isinstance(p, dict):
            return p
        # 1. Drop the hoistable user-facing copy / option fields wherever they live
        #    (preset when inline, cached when hoisted into gameInitOptions.strings):
        #    the widget `title`, and — for multiple-choice votes — the option list
        #    (`targets` / `poll.targets`) and `pollVoteTargetsOptions` display map.
        #    These are all now allowed to be themed per variant, so they must not
        #    break the tutorial-vs-emeralds MECHANICS comparison.
        for sect in ("preset", "cached", "computed"):
            if isinstance(p.get(sect), dict):
                for fld in ("title", "targets", "poll.targets", "pollVoteTargetsOptions"):
                    p[sect].pop(fld, None)
        # 2. Blank the question formatString's `format` param (its value AND type,
        #    since hoisting flips it from preset literal to cached reference).
        question = (p.get("computed") or {}).get("question")
        if isinstance(question, dict) and question.get("selector") == "formatString":
            for prm in question.get("params", []):
                if isinstance(prm, dict) and prm.get("name") == "format":
                    prm["type"] = "<hoistable>"
                    prm["value"] = "<hoistable>"
        return p

    @staticmethod
    def _strip_tutorial_svc_hoistable(entry: Any) -> Any:
        """Normalize a tutorial-vote saveValueInCache entry (used for the emeralds
        comparison) so that a hoisted vote-option COMPARISON literal still matches.

        The `learners` logic checks `contains(voteResult, "Everybody!")`; that option
        string is now allowed to be hoisted into gameInitOptions.strings and referenced
        as a cached list element (e.g. `everybodyNobodyTargets.0`). Only the `element`
        of a `contains` over the whole `voteResult` list is neutralized — every other
        mechanic in the entry is still compared verbatim against emeralds."""
        if isinstance(entry, dict):
            out = {k: Validator._strip_tutorial_svc_hoistable(v) for k, v in entry.items()}
            if out.get("selector") == "contains" and isinstance(out.get("params"), list):
                over_voteresult = any(
                    isinstance(p, dict) and p.get("name") == "list"
                    and p.get("type") == "cached" and p.get("value") == "voteResult"
                    for p in out["params"])
                if over_voteresult:
                    for p in out["params"]:
                        if isinstance(p, dict) and p.get("name") == "element":
                            p["type"] = "<hoistable>"
                            p["value"] = "<hoistable>"
            return out
        if isinstance(entry, list):
            return [Validator._strip_tutorial_svc_hoistable(v) for v in entry]
        return entry

    @staticmethod
    def _strip_end_of_round_svc_hoistable(entry: Any) -> Any:
        """Normalize an end-of-round-vote saveValueInCache entry (used for the emeralds
        comparison) so that hoisted vote-option COMPARISON literals still match.

        The playAgain/reset logic compares the vote result against option strings via
        `isTargetGotMajority(voteResult, target="I'M SO DONE" / "Reset scores")`; those
        option strings are now allowed to be hoisted into gameInitOptions.strings and
        referenced as cached list elements (e.g. `resetScoresKeepScoresTargets.2`). Only
        the `target` param of `isTargetGotMajority` is neutralized — all other mechanics
        are still compared verbatim against emeralds."""
        if isinstance(entry, dict):
            out = {k: Validator._strip_end_of_round_svc_hoistable(v) for k, v in entry.items()}
            if out.get("selector") == "isTargetGotMajority" and isinstance(out.get("params"), list):
                for p in out["params"]:
                    if isinstance(p, dict) and p.get("name") == "target":
                        p["type"] = "<hoistable>"
                        p["value"] = "<hoistable>"
            return out
        if isinstance(entry, list):
            return [Validator._strip_end_of_round_svc_hoistable(v) for v in entry]
        return entry

    @staticmethod
    def _refs_vote_result(obj: Any) -> bool:
        """Return True if obj contains any string starting with 'lastActionResult.voteResult'."""
        if isinstance(obj, str):
            return obj.startswith("lastActionResult.voteResult")
        if isinstance(obj, dict):
            return any(Validator._refs_vote_result(v) for v in obj.values())
        if isinstance(obj, list):
            return any(Validator._refs_vote_result(v) for v in obj)
        return False

    @staticmethod
    def _comparable_action(action: dict) -> dict:
        """Extract only payload + saveValueInCache for reference comparisons.
        Top-level fields like skipCondition can legitimately vary per game."""
        return {k: action[k] for k in ("payload", "saveValueInCache") if k in action}

    @staticmethod
    def _find_tutorial_vote_in(data: dict) -> Optional[dict]:
        """Find the tutorial createMixVote (saves learners + tutorial) in beforeLoopActions."""
        for action in data.get("beforeLoopActions", []):
            if not isinstance(action, dict) or action.get("key") != "createMixVote":
                continue
            svc_names = {e.get("name") for e in action.get("saveValueInCache", []) if isinstance(e, dict)}
            if "learners" in svc_names and "tutorial" in svc_names:
                return action
        return None

    @staticmethod
    def _find_end_of_round_vote_in(data: dict) -> Optional[dict]:
        """Find the end-of-round createVote (saves playAgain) anywhere in gameLoop."""
        def search(loop):
            for item in loop:
                if isinstance(item, dict):
                    for action in item.get("actions", []):
                        if not isinstance(action, dict) or action.get("key") != "createVote":
                            continue
                        svc_names = {e.get("name") for e in action.get("saveValueInCache", []) if isinstance(e, dict)}
                        if "playAgain" in svc_names:
                            return action
                elif isinstance(item, list):
                    result = search(item)
                    if result:
                        return result
            return None
        return search(data.get("gameLoop", []))

    @staticmethod
    def _skip_refs_tutorial(sc: Any) -> bool:
        """Return True if a skipCondition value references the 'tutorial' cache variable."""
        if isinstance(sc, str):
            return "tutorial" in sc
        if isinstance(sc, dict):
            v = sc.get("value")
            if isinstance(v, str) and v == "tutorial":
                return True
            return any(Validator._skip_refs_tutorial(x) for x in sc.values())
        if isinstance(sc, list):
            return any(Validator._skip_refs_tutorial(x) for x in sc)
        return False

    # ── Top-level structural pattern checks ──────────────────────────────────

    def _check_toplevel_patterns(self):
        self._check_timing_fields()
        self._check_roles()
        self._check_create_deck_pattern()
        self._check_card_game_setup()
        self._check_show_all_hands_decision()
        self._check_custom_deck_public()
        self._check_tutorial_pattern()
        self._check_tutorial_group()
        self._check_end_of_round_vote()
        self._check_post_game_notification()
        self._check_host_snippet()
        self._check_host_display()
        self._check_widget_visibility()
        self._check_increase_hand_height_pair()
        self._check_card_movement_targets()
        self._check_select_element_shorthand()
        self._check_get_card_field_scope()
        self._check_param_tuple_leak()
        self._check_html_in_action_text()
        self._check_repeated_subexpressions()
        self._check_videobox_decks_initialized()
        self._check_check_win_condition()
        self._check_win_condition_defined()
        self._check_post_game_actions_required()
        self._check_winners_returns_names()
        self._check_winners_info()
        self._check_create_moment()
        self._check_guess_chat()
        self._check_save_value_in_cache_shape()
        self._check_strings_not_overwritten()
        self._check_no_nested_groups_in_repeat_parallel()
        self._check_cardback_resolves()
        self._check_move_cards_payload()
        self._check_select_central_widget_deck()
        self._check_asset_urls_resolve()
        self._check_spectator_transitions()
        self._check_contains_list_initialized()
        self._check_ai_bot_options()

    def _check_ai_bot_options(self):
        """gameInitOptions' AI-bot keys, and the fields read off setMasterClue's result."""
        if not isinstance(self.data, dict):
            return
        gio = self.data.get("gameInitOptions") or {}
        for k in AI_BOT_MODEL_KEYS:
            if k in gio and not (isinstance(gio[k], str) and "/" in gio[k]):
                self.warn(f"gameInitOptions.{k}", f"'{k}' is {gio[k]!r}; it takes an OpenRouter model id "
                                                  "such as 'anthropic/claude-opus-5.5'.")
        if "aiBotReasoning" in gio:
            level = gio["aiBotReasoning"]
            if not isinstance(level, str):
                self.err("gameInitOptions.aiBotReasoning",
                         f"'aiBotReasoning' must be a string effort level such as 'medium' (got {level!r}).")
            elif level not in AI_BOT_REASONING_LEVELS:
                self.warn("gameInitOptions.aiBotReasoning",
                          f"'aiBotReasoning' is {level!r}; expected one of {sorted(AI_BOT_REASONING_LEVELS)} "
                          "(only 'medium' is confirmed in a Ludio setup).")

        def field_reads(o, out):
            """(field, has_default) for each getObjectField(obj=lastActionResult, field=...) under o."""
            if isinstance(o, dict):
                if o.get("selector") == "getObjectField":
                    ps = {p.get("name"): p for p in o.get("params", []) if isinstance(p, dict)}
                    obj, fld = ps.get("obj", {}), ps.get("field", {})
                    if (obj.get("type") == "cached" and obj.get("value") == "lastActionResult"
                            and fld.get("type") == "preset"):
                        out.append((fld.get("value"), "defaultValue" in ps))
                for v in o.values():
                    field_reads(v, out)
            elif isinstance(o, list):
                for v in o:
                    field_reads(v, out)
            return out

        def walk(o, path):
            if isinstance(o, dict):
                if o.get("key") == "setMasterClue":
                    for i, e in enumerate(o.get("saveValueInCache") or []):
                        if not isinstance(e, dict):
                            continue
                        p = f"{path}.saveValueInCache[{i}]"
                        for fld, has_default in field_reads(e.get("value"), []):
                            if fld not in MASTER_CLUE_RESULT_FIELDS:
                                self.warn(p, f"setMasterClue's result has no field {fld!r}; it has "
                                             f"{sorted(MASTER_CLUE_RESULT_FIELDS)}.")
                            elif fld in MASTER_CLUE_BOT_ONLY_FIELDS and not has_default:
                                self.warn(p, f"setMasterClue result field {fld!r} only comes from an AI "
                                             "Guide; give getObjectField a defaultValue for human Guides "
                                             "(e.g. [] for targetWords, 'no reasoning' for reasoning).")
                for k, v in o.items():
                    walk(v, f"{path}.{k}")
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

    def _check_contains_list_initialized(self):
        """A cache var used as the `list` arg of a `contains(...)` selector must
        have at least one write that's GUARANTEED to run before the contains()
        evaluates. If every write is inside a skipCondition'd action, some
        runtime paths leave the var undefined, and the contains() will fail
        with 'contains list argument is not array'. Ludio's logicalAND does
        NOT short-circuit, so guarding the contains with a per-slot is-active
        check does NOT prevent evaluation.

        Heuristic: search beforeLoopActions for any action with no skipCondition
        that writes the var. If none exists, warn.

        The CnR per-turn label recompute hit this on 2026-05-20 — stashes_blue
        / stashes_green were only written inside skipCondition'd per-slot
        actions for inactive Robber slots, so in a 4-player game (numRobbers=1)
        they were undefined when label_stash_selector evaluated
        contains(stashes_blue, currentCell) every turn.
        """
        # 1. Every cache var read as `contains.list` (root only — drop any
        #    dotted-path or [i] suffix).
        contains_list_reads: dict = {}  # name → first-seen path

        def find_contains(node, path=""):
            if isinstance(node, dict):
                if node.get("selector") == "contains":
                    params = {p.get("name"): p for p in node.get("params", []) if isinstance(p, dict)}
                    lst = params.get("list") or {}
                    if lst.get("type") == "cached" and isinstance(lst.get("value"), str):
                        root = lst["value"].split(".")[0].split("[")[0]
                        contains_list_reads.setdefault(root, path or "(root)")
                for k, v in node.items():
                    find_contains(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    find_contains(v, f"{path}[{i}]")
        find_contains(self.data)

        # 2. Every cache var written in beforeLoopActions by an action with
        #    NO skipCondition (i.e., guaranteed to run regardless of player
        #    count / role assignment).
        unconditional_writes: set = set()
        before = self.data.get("beforeLoopActions")
        if not isinstance(before, list):
            return
        for action in before:
            if not isinstance(action, dict):
                continue
            if action.get("skipCondition"):
                continue
            svc = action.get("saveValueInCache")
            if not isinstance(svc, list):
                continue
            for entry in svc:
                if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                    unconditional_writes.add(entry["name"].split(".")[0])

        # 3. Warn for vars read by contains() that have no guaranteed write.
        for name, first_path in sorted(contains_list_reads.items()):
            if name in unconditional_writes:
                continue
            if name in BUILTIN_CACHE_VARS:
                continue
            if name not in self.cache_vars:
                continue  # unknown ref — flagged elsewhere
            self.warn(first_path,
                      f"cache var {name!r} is used as the list arg of a contains() "
                      f"selector but every write to it in beforeLoopActions is "
                      f"guarded by a skipCondition. If any path evaluates contains() "
                      f"before that conditional write fires, you'll hit runtime "
                      f"\"contains list argument is not array\". Add "
                      f"cache({name!r}, []) to your initial-cache block (or another "
                      f"unconditional action) so the var is always at least an "
                      f"empty list. (Ludio's logicalAND does not short-circuit, so "
                      f"guarding the contains with a per-slot 'is-active' check does "
                      f"NOT prevent it from firing for inactive slots.)")

    def _check_check_win_condition(self):
        """At least one gameLoop action group must carry 'checkWinCondition': true,
        otherwise the engine never evaluates winCondition and the game never ends.

        The flag is set at the stage (action-group) level, not on an individual
        action. Common patterns: an empty trailing stage with just
        {"actions": [], "checkWinCondition": true} (handshake.json, contour.json),
        or attaching the flag to the final stage that bumps the round counter
        (enigma.json). Both work — the engine checks the condition after the
        stage completes.
        """
        loop = self.data.get("gameLoop")
        if not isinstance(loop, list) or not loop:
            return
        has_check = any(isinstance(s, dict) and s.get("checkWinCondition") is True
                        for s in loop)
        if not has_check:
            self.err("gameLoop",
                     "No action group has 'checkWinCondition': true — the engine "
                     "never evaluates winCondition, so the game can never end. Add "
                     "a stage (typically the trailing win-check stage) with "
                     "\"checkWinCondition\": true at the stage level (alongside "
                     "'name'/'actions', NOT inside an action). See handshake.json "
                     "or enigma.json for the canonical pattern.")

    def _check_win_condition_defined(self):
        """Every game must define one of `winCondition` or `playersWinCondition` at
        the top level. Without one of these, the `checkWinCondition: true` flag on
        an action group has nothing to evaluate, so the engine never ends the game.
        Symptom in the wild: 'cannot convert undefined or null to object' thrown
        right after the play-again vote, because the engine tries to iterate the
        winners dict that was never populated.

        - `winCondition`: dict mapping team/role names to boolean selectors. Use
           this for team-based games (Mafia, Avalon, Codenames).
        - `playersWinCondition`: a selector that returns the winning player IDs.
           Use this for individual-score games (Hearts, Roundabout, Willpower).
           Canonical value: `{"selector": "getPlayersWithMaxScore"}` so the
           highest-score player(s) win when the host ends the game.
        """
        if not isinstance(self.data, dict):
            return
        if "gameInitOptions" not in self.data and "gameLoop" not in self.data:
            return  # Not a game JSON; skip (e.g. cards-only JSON).
        if "winCondition" in self.data or "playersWinCondition" in self.data:
            return
        self.err("(top-level)",
                 "Missing winCondition / playersWinCondition. Every game JSON must "
                 "define exactly one — without it, the engine has no condition to "
                 "evaluate when an action group's `checkWinCondition: true` fires "
                 "(symptom: 'cannot convert undefined or null to object' after the "
                 "play-again vote). Use `winCondition` (dict: team → selector) for "
                 "team-based games or `playersWinCondition` (selector returning the "
                 "winning player IDs) for individual-score games. Default for the "
                 "latter: {\"selector\": \"getPlayersWithMaxScore\"}.")

    def _check_asset_urls_resolve(self):
        """HEAD-check every asset URL in gameInitOptions.{images,animations,
        soundboard} to make sure it actually serves a real file.

        Catches the silent killers: typos in URLs, doubled path prefixes (e.g.
        accidentally concatenating `/image/upload` + `/video/upload/...`),
        forgotten uploads, expired/private files. These rarely show up before
        a playtest because the engine just plays nothing on a 404 and moves on.

        Asset shapes:
          - gameInitOptions.images.<key>.url  → string URL
          - gameInitOptions.animations.<key>  → string URL (lottie .json/.lottie)
          - gameInitOptions.soundboard.<channel>.<sound>  → string URL

        HTTP non-2xx is an error (real bug). Network failure / timeout is a
        warning (transient, don't block validation in offline envs).

        Set env var `LUDIO_VALIDATOR_SKIP_NETWORK=1` to skip this check entirely
        (CI/airgapped environments).
        """
        import os
        if os.environ.get("LUDIO_VALIDATOR_SKIP_NETWORK"):
            return

        init = self.data.get("gameInitOptions")
        if not isinstance(init, dict):
            return

        urls = []  # list of (url, validator_path)

        images = init.get("images") or {}
        if isinstance(images, dict):
            for k, v in images.items():
                if isinstance(v, dict) and isinstance(v.get("url"), str) and v["url"].startswith("http"):
                    urls.append((v["url"], f"gameInitOptions.images.{k}.url"))

        anims = init.get("animations") or {}
        if isinstance(anims, dict):
            for k, v in anims.items():
                if isinstance(v, str) and v.startswith("http"):
                    urls.append((v, f"gameInitOptions.animations.{k}"))

        sb = init.get("soundboard") or {}
        if isinstance(sb, dict):
            for channel, sounds in sb.items():
                if not isinstance(sounds, dict):
                    continue
                for sname, surl in sounds.items():
                    if isinstance(surl, str) and surl.startswith("http"):
                        urls.append((surl, f"gameInitOptions.soundboard.{channel}.{sname}"))

        if not urls:
            return

        import urllib.request
        import urllib.error
        from concurrent.futures import ThreadPoolExecutor, as_completed

        def probe(url):
            # HEAD first; some CDNs reject HEAD — fall back to GET-with-Range.
            for method, headers in [("HEAD", {}), ("GET", {"Range": "bytes=0-0"})]:
                try:
                    req = urllib.request.Request(url, method=method, headers={
                        **headers,
                        "User-Agent": "Mozilla/5.0 (validate_game_json)",
                    })
                    with urllib.request.urlopen(req, timeout=8) as resp:
                        return ("ok", resp.status)
                except urllib.error.HTTPError as e:
                    if e.code == 405 and method == "HEAD":
                        continue  # try GET-Range
                    return ("http_err", e.code)
                except Exception as e:
                    return ("net_err", str(e)[:80])
            return ("net_err", "exhausted methods")

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(probe, u): (u, p) for u, p in urls}
            for fut in as_completed(futures):
                url, path = futures[fut]
                kind, info = fut.result()
                if kind == "ok":
                    continue
                if kind == "http_err":
                    self.err(path,
                             f"Asset URL returned HTTP {info}: {url!r}. The engine "
                             "will silently fail to load this asset at runtime. "
                             "Common causes: typo, doubled path prefix (e.g. "
                             "`image/upload/video/upload/...`), file was never "
                             "uploaded, or the public_id/folder doesn't match.")
                else:  # net_err
                    self.warn(path,
                              f"Could not verify asset URL {url!r}: {info}. "
                              "Network may be offline; set LUDIO_VALIDATOR_SKIP_"
                              "NETWORK=1 to skip these checks.")

    def _check_move_cards_payload(self):
        """Validate moveCards payload fields against the documented spec:
          - `type` is REQUIRED and must be exactly "hand" or "deck" (no "card",
            "cards", or anything else — moveCards moves things BETWEEN containers,
            it doesn't have a "single-card" type)
          - To target specific cards by name, use `cardNames` (a list of strings,
            or a computed list selector) — NOT `cards`. The `cards` field is a
            common hallucination; the engine silently ignores it and moves the
            entire deck, which is rarely what you wanted.
        Both fields can appear in either `preset` or `computed` sections."""
        VALID_TYPES = {"hand", "deck"}

        def walk(item, path):
            if isinstance(item, dict):
                if item.get("key") == "moveCards":
                    payload = item.get("payload") or {}
                    preset = payload.get("preset") or {}
                    cached = payload.get("cached") or {}
                    computed = payload.get("computed") or {}
                    pp = f"{path}.payload"

                    # `type` is required and constrained
                    t = preset.get("type") if isinstance(preset, dict) else None
                    if t is None:
                        # Could in theory be cached/computed, but docs+examples only ever use preset
                        if "type" not in cached and "type" not in computed:
                            self.err(pp, "moveCards is missing required field `type`. "
                                         "It must be 'hand' (hand→hand) or 'deck' (deck→deck).")
                    elif t not in VALID_TYPES:
                        self.err(f"{pp}.preset.type",
                                 f"moveCards `type` must be 'hand' or 'deck', got {t!r}. "
                                 "There is no 'card' type — to move specific cards by name "
                                 "use type='deck' (or 'hand') and put the names in `cardNames`.")

                    # `cards` is a hallucinated field — the engine ignores it silently
                    for section_name, section in (("preset", preset), ("cached", cached), ("computed", computed)):
                        if isinstance(section, dict) and "cards" in section:
                            self.err(f"{pp}.{section_name}.cards",
                                     "moveCards has no `cards` field — the engine silently "
                                     "ignores it and ends up moving the entire source deck. "
                                     "To target specific cards by name, rename this field to "
                                     "`cardNames` (a list of strings, or a computed list selector).")
                for k, v in item.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(item, list):
                for i, x in enumerate(item):
                    walk(x, f"{path}[{i}]")

        walk(self.data, "")

    def _check_select_central_widget_deck(self):
        """selectCentralWidgetDeck.defaultSelect must be a DECK NAME — the deck that gets
        auto-selected when a player's timer runs out. It should be a string, or a
        cached/computed selector that resolves to one (e.g. randomElement over the `decks`
        list). A boolean `true` is a common mistake: the engine can't resolve it to a deck,
        so on timeout the action yields no usable result and downstream lookups
        (getCachedObjectValue(lastActionResult, actor), etc.) error out mid-game."""
        def walk(item, path):
            if isinstance(item, dict):
                if item.get("key") == "selectCentralWidgetDeck":
                    payload = item.get("payload") or {}
                    has_question = False
                    for section_name in ("preset", "cached", "computed"):
                        section = payload.get(section_name) or {}
                        if isinstance(section, dict) and "defaultSelect" in section:
                            ds = section["defaultSelect"]
                            if isinstance(ds, bool):
                                self.err(f"{path}.payload.{section_name}.defaultSelect",
                                         "selectCentralWidgetDeck `defaultSelect` must be a deck "
                                         "NAME (string) or a selector that resolves to one — not a "
                                         "boolean. On timeout the engine auto-picks this deck; a "
                                         "bool can't resolve to a deck, so the action yields no "
                                         "result and downstream lookups error out. Use e.g. a "
                                         "computed randomElement over the `decks` list.")
                        if isinstance(section, dict) and "question" in section:
                            has_question = True
                    if not has_question:
                        self.err(f"{path}.payload",
                                 "selectCentralWidgetDeck is missing a `question` — the actor sees "
                                 "no prompt telling them what to click. Add a `question` (usually a "
                                 "computed formatString) in preset/cached/computed. (Note: "
                                 "`privatePrompt` is optional and can be omitted — the action is "
                                 "still public and its result is hidden regardless.)")
                for k, v in item.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(item, list):
                for i, x in enumerate(item):
                    walk(x, f"{path}[{i}]")

        walk(self.data, "")

    def _check_cardback_resolves(self):
        """Every preset.cardback reference (createGenericCardWidget, createVideoboxDecks,
        etc.) must resolve to a real image — either a full http(s) URL or an alias key
        defined in gameInitOptions.images. A bare key like 'cardback' is valid only when
        gameInitOptions.images.cardback exists with a `url`. Aliases pointing at the
        transparent placeholder don't count as a cardback (the engine shows nothing
        and may throw)."""
        init = self.data.get("gameInitOptions") or {}
        images = init.get("images") or {}
        TRANSPARENT_TAIL = "transparent_sbx4wv.png"

        def is_url(s):
            return isinstance(s, str) and (s.startswith("http://") or s.startswith("https://"))

        def walk(obj, path):
            if isinstance(obj, dict):
                preset = obj.get("payload", {}).get("preset") if isinstance(obj.get("payload"), dict) else None
                if isinstance(preset, dict) and "cardback" in preset:
                    cb = preset["cardback"]
                    cb_path = f"{path}.payload.preset.cardback"
                    if not isinstance(cb, str) or not cb:
                        self.err(cb_path,
                                 f"`cardback` must be a non-empty URL or an image alias key, "
                                 f"got {cb!r}.")
                    elif is_url(cb):
                        if cb.endswith(TRANSPARENT_TAIL):
                            self.err(cb_path,
                                     "`cardback` points at the transparent placeholder. "
                                     "Use a real card-back image (e.g. the standard "
                                     "pirate_cardback_cii39m.png that Hearts/Euchre use, "
                                     "or upload a themed one).")
                    else:
                        alias = images.get(cb)
                        if not isinstance(alias, dict) or not alias.get("url"):
                            self.err(cb_path,
                                     f"`cardback: {cb!r}` is not a URL and no matching "
                                     f"alias exists in gameInitOptions.images. Add "
                                     f'`\"{cb}\": {{\"url\": \"<real card-back image URL>\"}}` '
                                     f"under gameInitOptions.images, or pass a full URL "
                                     f"directly.")
                        elif isinstance(alias.get("url"), str) and alias["url"].endswith(TRANSPARENT_TAIL):
                            self.err(cb_path,
                                     f"`cardback: {cb!r}` resolves via the alias to the "
                                     "transparent placeholder. The engine needs a real "
                                     "face-down image here — use the standard "
                                     "pirate_cardback_cii39m.png or upload a themed one.")
                for k, v in obj.items():
                    walk(v, f"{path}.{k}")
            elif isinstance(obj, list):
                for i, x in enumerate(obj):
                    walk(x, f"{path}[{i}]")

        walk(self.data, "")

    def _check_no_nested_groups_in_repeat_parallel(self):
        """A group carrying a `repeat` or `parallel` directive can ONLY contain plain
        actions in its `actions` list — not nested action groups. The engine doesn't
        recurse into sub-groups when iterating a repeat/parallel block; nested groups
        either silently no-op or trip mismatched-state crashes (e.g. an inner playCards
        sees stale outer-loop variables).

        For nested looping use a `[]` square-bracket loop at the gameLoop level —
        inside it you can place full action groups freely, and you control iteration by
        saving `isActionLoop: true/false` to cache (see willpower.json's trick loop,
        roundabout.json's trick body). A square-bracket loop also auto-populates a
        `loopIndex` cache var counting completed iterations.

        A "nested group" here is any dict with `name` plus `actions`/`repeat`/`parallel`.
        Plain actions have `key` (emptyAction, playCards, setRole, etc.)."""
        def is_action_group(item):
            return (
                isinstance(item, dict)
                and "name" in item
                and ("actions" in item or "repeat" in item or "parallel" in item)
            )

        def walk(item, path):
            if isinstance(item, dict):
                has_iter = "repeat" in item or "parallel" in item
                if has_iter:
                    actions = item.get("actions", [])
                    if isinstance(actions, list):
                        for i, a in enumerate(actions):
                            if is_action_group(a):
                                directive = "repeat" if "repeat" in item else "parallel"
                                self.err(
                                    f"{path}.actions[{i}]",
                                    f"Action group '{a.get('name')}' is nested inside a "
                                    f"`{directive}` group's `actions` list — the engine "
                                    f"does NOT iterate sub-groups inside a repeat/parallel "
                                    f"block. For nested looping, use a [] square-bracket "
                                    f"loop at the gameLoop level. Inside a square-bracket "
                                    f"loop you can place full action groups; set "
                                    f"`isActionLoop: false` via saveValueInCache to break "
                                    f"out (and use the auto-populated `loopIndex` cache "
                                    f"var if you need an iteration counter). See "
                                    f"willpower.json's trick loop for the pattern."
                                )
                for k, v in item.items():
                    walk(v, f"{path}.{k}")
            elif isinstance(item, list):
                for i, x in enumerate(item):
                    walk(x, f"{path}[{i}]")

        walk(self.data.get("gameLoop", []), "gameLoop")

    def _check_save_value_in_cache_shape(self):
        """A saveValueInCache entry's `value` is either the literal value, or a
        selector object (a dict with a `selector` key). It is NOT a typed param
        wrapper like `{type: "preset", value: V}` / `{type: "cached", value: "X"}`
        / `{type: "computed", value: <selector>}` — those wrappers belong inside
        SELECTOR PARAMS, not in saveValueInCache values. Mistake symptom: the
        engine treats the wrapper object as a literal cached value, so any
        downstream selector that expects a list/scalar gets `[object Object]`
        and crashes (e.g. 'concat argument is not list, list2: [object Object]')."""
        TYPED_KEYS = {"preset", "cached", "computed"}

        def looks_typed_wrapper(v):
            return (
                isinstance(v, dict)
                and set(v.keys()) == {"type", "value"}
                and v.get("type") in TYPED_KEYS
            )

        def walk(obj, path):
            if isinstance(obj, dict):
                svc = obj.get("saveValueInCache")
                if isinstance(svc, list):
                    for i, entry in enumerate(svc):
                        if not isinstance(entry, dict):
                            continue
                        v = entry.get("value")
                        entry_path = f"{path}.saveValueInCache[{i}]"
                        if looks_typed_wrapper(v):
                            t = v["type"]
                            inner = v["value"]
                            if t == "preset":
                                suggestion = f"value={inner!r:.80}"
                            elif t == "cached":
                                suggestion = (
                                    f'value={{"selector": "getCachedValue", '
                                    f'"params": [{{"name": "name", "type": "preset", '
                                    f'"value": "{inner}"}}]}}'
                                )
                            else:  # computed
                                suggestion = "value=<the selector object directly>"
                            self.err(
                                entry_path,
                                f"saveValueInCache value is a typed param wrapper "
                                f"({{type: {t!r}, value: ...}}). saveValueInCache values "
                                f"must be either the literal value itself or a selector "
                                f"object — never a typed wrapper. Use "
                                f"{suggestion} instead. (Typed wrappers belong inside "
                                f"selector params, not as saveValueInCache values.)"
                            )
                for k, vv in obj.items():
                    if k == "saveValueInCache":
                        continue  # handled above
                    walk(vv, f"{path}.{k}" if path else k)
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    walk(item, f"{path}[{i}]")

        walk(self.data, "")

    def _check_post_game_actions_required(self):
        """Every game with a defined win condition must also define `postGameActions`
        with at least one action — the engine has no built-in "you won" UI, so without
        postGameActions the players see nothing when the game ends. Canonical content:
        hideAllPlayersHands → setImagesRow (shrink) → createNotification announcing
        the winner → endClip. Copy from emeralds.json / coalition.json / roundabout.json."""
        if not isinstance(self.data, dict):
            return
        if "gameInitOptions" not in self.data and "gameLoop" not in self.data:
            return  # Not a game JSON; skip.
        has_win = "winCondition" in self.data or "playersWinCondition" in self.data
        if not has_win:
            return  # _check_win_condition_defined already errored on this.
        pga = self.data.get("postGameActions")
        if not isinstance(pga, list) or len(pga) == 0:
            self.err("(top-level)",
                     "Missing or empty `postGameActions`. Every game with a win condition "
                     "must define a non-empty postGameActions list — the engine fires it "
                     "after `playersWinCondition.gameOverCondition` flips true. Without it, "
                     "players see no end-game UI when the host votes to end. Canonical "
                     "content: hideAllPlayersHands → setImagesRow (maxHeight=10, transparent) "
                     "→ createNotification announcing the winner (header uses cached 'winner' "
                     "+ ifElse for wins/share) → endClip. Copy verbatim from emeralds.json, "
                     "coalition.json, or roundabout.json.")

    def _check_winners_returns_names(self):
        """For `playersWinCondition`, the `winners` selector must return a list of
        player NAMES (strings), not raw IDs — postGameActions notifications display
        `cached.winner` as text in `formatString`. The canonical pattern wraps the
        ID-returning selector (e.g. getPlayersWithMaxScore) in getPlayerNamesByIds.
        Without the wrap, the engine pipes raw UUIDs into the winner notification."""
        if not isinstance(self.data, dict):
            return
        pwc = self.data.get("playersWinCondition")
        if not isinstance(pwc, dict):
            return
        winners = pwc.get("winners")
        if not isinstance(winners, dict):
            self.err("playersWinCondition.winners",
                     "playersWinCondition.winners must be a selector object. Use "
                     "getPlayerNamesByIds wrapping getPlayersWithMaxScore (canonical: copy from "
                     "emeralds.json / roundabout.json / coalition.json).")
            return
        if winners.get("selector") != "getPlayerNamesByIds":
            self.err("playersWinCondition.winners",
                     "playersWinCondition.winners must use selector `getPlayerNamesByIds` "
                     "wrapping the ID-returning selector (e.g. getPlayersWithMaxScore). "
                     "Raw IDs break the postGameActions winner notification — `cached.winner` "
                     "is rendered as text via formatString. Canonical form (see emeralds.json):\n"
                     "  {\"selector\": \"getPlayerNamesByIds\", \"params\": [{\"name\": \"ids\", "
                     "\"type\": \"computed\", \"value\": {\"selector\": \"getPlayersWithMaxScore\"}}]}")

    def _check_winners_info(self):
        """`winnersInfo` is an OPTIONAL top-level block that records the structured
        outcome of a game, alongside (not instead of) winCondition /
        playersWinCondition.

        The distinction matters: winCondition / playersWinCondition resolve the
        winner to a display STRING. That string is fragile — a player renaming
        themselves mid-call changes it, and it carries no stable identity.
        winnersInfo.userIds instead stores the actual player IDs of the winning
        team, which is what downstream Ludio features should key off.

        Note the deliberate inversion vs _check_winners_returns_names: there,
        `playersWinCondition.winners` MUST be wrapped in getPlayerNamesByIds
        because it is rendered as text. Here the opposite holds — names defeat
        the entire purpose of the block.

        `highScore` / `lowScore` are optional score telemetry (e.g. tracking the
        highest score a game has ever produced). They only make sense where scores
        are comparable BETWEEN sessions — Rainbow Blackjack yes; most card games
        no, because players play a variable number of rounds, so the raw number
        says nothing.
        """
        if not isinstance(self.data, dict):
            return
        if "winnersInfo" not in self.data:
            return  # Optional block — absence is fine.

        wi = self.data["winnersInfo"]
        if not isinstance(wi, dict):
            self.err("winnersInfo",
                     f"winnersInfo must be an object mapping field → selector, got "
                     f"{type(wi).__name__}. Valid fields: {sorted(WINNERS_INFO_FIELDS)}.")
            return

        for field in wi:
            if field not in WINNERS_INFO_FIELDS:
                self.err(f"winnersInfo.{field}",
                         f"Unknown winnersInfo field '{field}'. Valid fields: "
                         f"{sorted(WINNERS_INFO_FIELDS)}.")

        # userIds is the reason the block exists.
        if "userIds" not in wi:
            self.err("winnersInfo",
                     "winnersInfo is missing 'userIds' — the whole point of the block "
                     "is recording the winning players' actual IDs (highScore/lowScore "
                     "are optional extras). Use an ID-returning selector, e.g. "
                     "{\"selector\": \"getPlayersFromTeam\", \"params\": [{\"name\": "
                     "\"teamId\", \"type\": \"cached\", \"value\": \"<winning team>\"}]}.")
        else:
            uids = wi["userIds"]
            if not isinstance(uids, dict) or "selector" not in uids:
                self.err("winnersInfo.userIds",
                         "winnersInfo.userIds must be a selector object returning a list "
                         "of player IDs (e.g. getPlayersFromTeam, getPlayersWithMaxScore).")
            else:
                sel = uids.get("selector")
                if sel == "getPlayerNamesByIds":
                    self.err("winnersInfo.userIds",
                             "winnersInfo.userIds uses 'getPlayerNamesByIds', which returns "
                             "display NAMES, not IDs — that defeats the purpose of the block. "
                             "Names are exactly the fragile value winnersInfo exists to avoid "
                             "(they change when a player renames themselves mid-call). Drop the "
                             "wrapper and use the ID-returning selector directly. "
                             "(playersWinCondition.winners is the opposite case — it IS rendered "
                             "as text and does need the wrapper.)")
                elif sel in _SCALAR_RETURNING_SELECTORS:
                    self.err("winnersInfo.userIds",
                             f"winnersInfo.userIds uses '{sel}', which returns a single scalar. "
                             "It must return a LIST of player IDs — even a solo winner is a "
                             "one-element list. Wrap it with createList, or use a list-returning "
                             "selector such as getPlayersFromTeam / getPlayersWithMaxScore.")

        # highScore / lowScore are single numbers, never lists.
        for field in ("highScore", "lowScore"):
            if field not in wi:
                continue
            val = wi[field]
            if isinstance(val, bool) or not isinstance(val, (dict, int, float)):
                self.err(f"winnersInfo.{field}",
                         f"winnersInfo.{field} must be a selector object returning a number "
                         f"(or a literal number), got {type(val).__name__}.")
            elif isinstance(val, dict):
                if "selector" not in val:
                    self.err(f"winnersInfo.{field}",
                             f"winnersInfo.{field} must be a selector object returning a number.")
                elif val["selector"] in _LIST_RETURNING_SELECTORS:
                    self.err(f"winnersInfo.{field}",
                             f"winnersInfo.{field} uses '{val['selector']}', which returns a "
                             f"list. {field} is a single number — use a scalar selector such as "
                             f"maxValue / minValue (or getCachedValue on a score variable).")

    def _check_create_moment(self):
        """`createMoment` saves a moment of the game to the Moments feed (devs, 2026-12-02).

        Fields: `description` (required text), `withScreenshot` (bool: a screenshot
        of the game screen with every face hidden), `mediaUrl` (an image the game
        already has, e.g. a drawing or album; ignored when withScreenshot is true),
        `visibility` ("public" | "players_only"; omitted = public for public-lobby
        calls, else players_only). Checks:

        1. `list1` / `list2` are no longer used: warn so they get removed.
        2. `withScreenshot` must be a boolean; `visibility` one of the two values.
        3. A `takeWidgetScreenshot` result (lastActionResult.cloudinaryUrl, or a
           cache var holding one) as mediaUrl is an ERROR: that screenshot shows
           players' faces. Use `withScreenshot: true` instead.
        4. `mediaUrl` alongside `withScreenshot: true` is ignored: warn.
        5. A `description` preset must be non-empty text.
        """
        # Cache vars that hold a takeWidgetScreenshot result.
        shot_vars = set()

        def collect(node):
            if isinstance(node, dict):
                for e in node.get("saveValueInCache") or []:
                    if isinstance(e, dict) and "cloudinaryUrl" in json.dumps(e.get("value")):
                        shot_vars.add(e.get("name") or e.get("key"))
                for v in node.values():
                    collect(v)
            elif isinstance(node, list):
                for v in node:
                    collect(v)
        collect(self.data)
        shot_vars.discard(None)

        def scan(actions, path):
            for i, a in enumerate(actions):
                if not isinstance(a, dict) or a.get("key") != "createMoment":
                    continue
                apath = f"{path}[{i}]"
                pay = a.get("payload") or {}
                preset   = pay.get("preset")   if isinstance(pay.get("preset"), dict) else {}
                cached   = pay.get("cached")   if isinstance(pay.get("cached"), dict) else {}
                computed = pay.get("computed") if isinstance(pay.get("computed"), dict) else {}
                fields = set(preset) | set(cached) | set(computed)

                dead = sorted(f for f in ("list1", "list2") if f in fields)
                if dead:
                    self.warn(apath, f"createMoment {dead} are no longer used (Moments are per game, "
                                     "not per player pair); remove them.")

                ws = preset.get("withScreenshot")
                if "withScreenshot" in preset and not isinstance(ws, bool):
                    self.err(f"{apath}.payload.preset.withScreenshot",
                             f"createMoment 'withScreenshot' must be true or false (got {ws!r}).")
                vis = preset.get("visibility")
                if "visibility" in preset and vis not in ("public", "players_only"):
                    self.err(f"{apath}.payload.preset.visibility",
                             f"createMoment 'visibility' must be \"public\" or \"players_only\" "
                             f"(got {vis!r}). Omit it for the default (public in public-lobby "
                             "calls, otherwise players_only).")
                desc = preset.get("description")
                if "description" in preset and (not isinstance(desc, str) or not desc.strip()):
                    self.err(f"{apath}.payload.preset.description",
                             f"createMoment 'description' is {desc!r}; it must be non-empty text.")

                if "mediaUrl" in fields and ws is True:
                    self.warn(apath, "createMoment has 'withScreenshot: true' AND 'mediaUrl'; the "
                                     "engine ignores mediaUrl when withScreenshot is on. Keep one.")

                media = cached.get("mediaUrl")
                media_src = json.dumps(computed.get("mediaUrl")) if "mediaUrl" in computed else ""
                from_shot = (
                    (isinstance(media, str) and (media.split(".")[0] == "lastActionResult"
                                                 or media.split(".")[0] in shot_vars))
                    or "cloudinaryUrl" in media_src
                    or (i > 0 and isinstance(actions[i - 1], dict)
                        and actions[i - 1].get("key") == "takeWidgetScreenshot"
                        and "mediaUrl" in fields)
                )
                if from_shot:
                    self.err(f"{apath}.payload",
                             "createMoment mediaUrl comes from a takeWidgetScreenshot result, which "
                             "shows players' faces. For a screenshot of the call use "
                             "'withScreenshot: true' (faces hidden) and drop mediaUrl; keep mediaUrl "
                             "only for an image the game already has (a drawing, an album).")

        def walk(node, path):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k == "actions" and isinstance(v, list):
                        scan(v, f"{path}.actions" if path else "actions")
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

    def _check_guess_chat(self):
        """Guess chat wiring, per the dev blueprint "Drawing chat" (ecfa904d):

        1. Every createGuessChat `chatId` must be opened by an openGuessChat with
           the same chatId, or no chat exists for the guesses to land in.
        2. createGuessChat's `actor` is ONE guesser, so it belongs in a
           `parallel: {"type": "smart", "qnt": <number of guessers>}` group, with
           actor = selectElement(guessers, spaIndex). Outside one, only one
           player can guess.
        3. A guess chat with no drawing alongside it has nothing to guess at:
           warn if the game has createGuessChat but no createDrawing.
        """
        opened, uses, has_drawing = set(), [], [False]

        def scan_group(group, gpath):
            par = group.get("parallel") if isinstance(group.get("parallel"), dict) else None
            for i, a in enumerate(group.get("actions") or []):
                if not isinstance(a, dict):
                    continue
                k, pre = a.get("key"), ((a.get("payload") or {}).get("preset") or {})
                if k == "createDrawing":
                    has_drawing[0] = True
                elif k == "openGuessChat" and isinstance(pre.get("chatId"), str):
                    opened.add(pre["chatId"])
                elif k == "createGuessChat":
                    uses.append((f"{gpath}.actions[{i}]", pre.get("chatId"), par))

        for sec in ("beforeLoopActions", "gameLoop", "postGameActions"):
            items = self.data.get(sec) if isinstance(self.data, dict) else None
            if not isinstance(items, list):
                continue
            # beforeLoop/postGame are flat action lists; gameLoop is a list of groups.
            if sec != "gameLoop":
                scan_group({"actions": items}, sec)
            else:
                for gi, g in enumerate(items):
                    if isinstance(g, dict):
                        scan_group(g, f"gameLoop[{gi}]")

        for path, chat_id, par in uses:
            if chat_id is not None and chat_id not in opened:
                self.err(path, f"createGuessChat uses chatId {chat_id!r}, but no openGuessChat opens "
                               f"it (opened: {sorted(opened) or 'none'}). Add openGuessChat with "
                               f"chatId {chat_id!r} (beforeLoopActions, and at each turn's start "
                               "with nextDrawer).")
            if not par or par.get("type") != "smart":
                self.warn(path, "createGuessChat takes ONE guesser as 'actor'; put it in a "
                                "'parallel': {\"type\": \"smart\", \"qnt\": <number of guessers>} group "
                                "with actor = selectElement(guessers, spaIndex), or only one player "
                                "can guess.")
        if uses and not has_drawing[0]:
            self.warn(uses[0][0], "createGuessChat with no createDrawing anywhere in the game: "
                                  "there is nothing to guess at. The blueprint runs createDrawing "
                                  "(terminationCondition 'time', duration 0, advanced) in an "
                                  "independent parallel group (isLast false) right before the guess "
                                  "group, so the drawing stays live while players guess.")

    def _check_spectator_transitions(self):
        """If `allowPlayerBecomeSpectator` is enabled, the game must:
          1. Define `turnPlayerToSpectatorActions` at the top level (the action
             block the engine fires when a player drops to spectator), AND
          2. Carry `turnPlayersToSpectators: true` on at least one gameLoop action
             group — this is the trigger that lets the engine actually fire that
             block. Without the group-level flag the transition section is dead
             code: the player UI shows a leave option, but the engine never runs
             the recall/refresh actions and downstream state goes stale.

        Symmetric check for `allowSpectatorBecomePlayer` ↔
        `turnSpectatorToPlayerActions` + `turnSpectatorsToPlayers: true`.

        Pair this with [[feedback_spectator_to_player_checklist]] (memory) for the
        per-game implementation detail.
        """
        init = self.data.get("gameInitOptions")
        if not isinstance(init, dict):
            return
        loop = self.data.get("gameLoop")
        loop_groups = loop if isinstance(loop, list) else []

        def _has_group_flag(flag_name: str) -> bool:
            """True if at least one top-level action group in gameLoop carries
            `flag_name: true` (groups inside trick-loop arrays count too)."""
            def walk(item) -> bool:
                if isinstance(item, dict):
                    if item.get(flag_name) is True:
                        return True
                    # Group can also be nested inside a list-of-groups (action-loop pattern).
                if isinstance(item, list):
                    return any(walk(x) for x in item)
                return False
            return any(walk(g) for g in loop_groups)

        for direction, allow_field, actions_field, flag_field in (
            ("player → spectator", "allowPlayerBecomeSpectator",
             "turnPlayerToSpectatorActions", "turnPlayersToSpectators"),
            ("spectator → player", "allowSpectatorBecomePlayer",
             "turnSpectatorToPlayerActions", "turnSpectatorsToPlayers"),
        ):
            block = self.data.get(actions_field)
            if init.get(allow_field) is not True:
                # The reverse trap (Skedoodle, 2026-12-02): the transition block and the
                # group flag exist, but the allow flag doesn't, so the engine never
                # offers the transition and the whole block is dead code.
                if isinstance(block, list) and block and _has_group_flag(flag_field):
                    self.warn(f"gameInitOptions.{allow_field}",
                              f"`{actions_field}` and a `{flag_field}` group are defined, but "
                              f"`gameInitOptions.{allow_field}` is not true, so the engine never "
                              f"allows the {direction} transition and that block never runs. Set "
                              f"`\"{allow_field}\": true`, or delete the block if the game "
                              f"deliberately has a fixed roster.")
                continue
            if not isinstance(block, list) or not block:
                self.err(f"gameInitOptions.{allow_field}",
                         f"`{allow_field}: true` requires a top-level "
                         f"`{actions_field}` list of actions — the engine fires that "
                         f"block on every {direction} transition. Without it, the "
                         f"transition leaves state inconsistent (hands not recalled, "
                         f"player lists stale, etc.).")
            if not _has_group_flag(flag_field):
                self.err(f"gameInitOptions.{allow_field}",
                         f"`{allow_field}: true` and `{actions_field}` are defined, "
                         f"but no gameLoop action group has `{flag_field}: true` — "
                         f"so the engine never actually runs the transition block. "
                         f"Add `\"{flag_field}\": true` (at the group level, NOT "
                         f"inside an action) to the dedicated 'Change Players' "
                         f"group at the end of gameLoop. See Roundabout for the "
                         f"canonical placement (empty trailing group, with "
                         f"`changeLayout` at the tail of the actions list).")

    def _check_select_element_shorthand(self):
        """Flag `selectElement(list=cached:X, index=preset:N)` — Ludio supports a
        cache-path shorthand `cached: "X.N"` that's equivalent and one selector lighter.

        Only fires when BOTH the list is a cached reference (so the dotted path can
        resolve) AND the index is a preset integer (so the path is statically known).
        Mixed cases (list computed, index cached) stay as full selectors.

        NOT suggested for the top-level `value` of a saveValueInCache entry. The
        shorthand is a *param* form: `{"type": "cached", "value": "order.0"}`. A
        saveValueInCache value has no type tag, so the same string is stored as a
        LITERAL — the var ends up holding the characters "order.0" rather than a
        player id, and the failure surfaces much later as "Cannot read properties
        of undefined". Taking this advice there is a crash, not a cleanup.
        """
        def walk(node, path=""):
            if isinstance(node, dict):
                # e.g. "...saveValueInCache[0].value" — the entry's own value.
                if re.search(r"\.saveValueInCache\[\d+\]\.value$", path):
                    return
                if node.get("selector") == "selectElement":
                    params = {p.get("name"): p for p in node.get("params", []) if isinstance(p, dict)}
                    lst = params.get("list") or {}
                    idx = params.get("index") or {}
                    if (lst.get("type") == "cached" and isinstance(lst.get("value"), str)
                        and idx.get("type") == "preset" and isinstance(idx.get("value"), int)):
                        self.warn(path or "(root)",
                                  f"selectElement(list=cached:{lst['value']!r}, index=preset:{idx['value']}) "
                                  f"can be rewritten as cached:{lst['value']}.{idx['value']!s} "
                                  f"— Ludio reads the dotted path from the cached value. "
                                  f"Saves one selector and reads cleaner.")
                for k, v in node.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

    def _check_param_tuple_leak(self):
        """Catch a silent, syntactically-valid mistake: a value that should be a selector
        object (or literal) but is instead a 2- or 3-element LIST whose first element is the
        string "cached" / "preset" / "computed". That is a param 'tuple' (name,type,value form
        collapsed to [type, value]) that leaked into a saveValueInCache value, a skipCondition,
        or a param `value`. At runtime it becomes a literal list of strings — e.g. saving
        sum_x = ["cached","zeroPlayers"] instead of getCachedValue("zeroPlayers") — so later
        selectElement/add on it yields garbage strings ('add argument is not a number').
        To COPY a cached var into a new var use getCachedValue; for a computed value use the
        selector object directly; for a literal use the raw value. (Found in Pageant 2026-08-07.)"""
        MAGIC = {"cached", "preset", "computed"}

        def looks_like_leak(v):
            return (isinstance(v, list) and 2 <= len(v) <= 3
                    and isinstance(v[0], str) and v[0] in MAGIC)

        def walk(node, path):
            if isinstance(node, dict):
                # saveValueInCache entries: {"name":.., "value": <leak>}
                if "value" in node and looks_like_leak(node.get("value")) and "name" in node:
                    self.err(f"{path}.value",
                             f"value is the literal list {node['value']!r} — this is a leaked "
                             f"param tuple. To copy a cached var use getCachedValue; a computed "
                             f"value should be the selector object; a literal should be raw.")
                for k, v in node.items():
                    if looks_like_leak(v) and k in ("value", "skipCondition", "thenValue", "elseValue", "condition"):
                        self.err(f"{path}.{k}",
                                 f"{k} is the literal list {v!r} — leaked param tuple "
                                 f"(use getCachedValue / the selector object / a raw literal).")
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

    # Selectors that pass card-ID-ness through from a list/element argument. E.g.
    # selectElement(<list of card IDs>, i) is still a card ID; sublist(...) is still a
    # list of card IDs. Maps selector -> the param name that carries the card IDs.
    _CARD_ID_PASS_THROUGH = {
        "selectElement": "list", "sublist": "list", "shuffleList": "list",
        "unique": "list", "randomElement": "list", "randomElementsList": "list",
    }

    @staticmethod
    def _is_card_id_ref_str(s, card_id_vars):
        """True if the cached-reference string `s` names a playCards-result card-ID source:
        the built-in 'lastActionResult.cards' (or a dotted/indexed path off it), or a cache
        variable already known to hold card IDs."""
        if not isinstance(s, str):
            return False
        if s == "lastActionResult.cards" or s.startswith("lastActionResult.cards.") \
                or s.startswith("lastActionResult.cards["):
            return True
        root = s.split(".")[0].split("[")[0]
        return root in card_id_vars

    def _param_is_card_id(self, param, card_id_vars):
        """True if a param entry ({name,type,value}) resolves to a card ID / list of card IDs."""
        if not isinstance(param, dict):
            return False
        if param.get("type") == "cached":
            return self._is_card_id_ref_str(param.get("value"), card_id_vars)
        if param.get("type") == "computed":
            return self._value_is_card_id(param.get("value"), card_id_vars)
        return False  # preset literal

    def _value_is_card_id(self, value, card_id_vars):
        """True if a computed selector value resolves to a card ID / list of card IDs.
        Traces ONLY through card-ID sources (getHandCardsIdsByName / lastActionResult.cards)
        and pass-through list ops — NOT through arbitrary selectors, so e.g. a variable set
        by getCardField(...) (a suit/food scalar) is never mistaken for a card ID."""
        if not isinstance(value, dict):
            return False
        sel = value.get("selector")
        params = value.get("params", [])

        def pget(pname):
            return next((p for p in params
                         if isinstance(p, dict) and p.get("name") == pname), None)

        if sel == "getHandCardsIdsByName":
            return True
        if sel == "getCachedValue":
            nm = pget("name")
            return nm is not None and nm.get("type") == "preset" \
                and self._is_card_id_ref_str(nm.get("value"), card_id_vars)
        if sel in self._CARD_ID_PASS_THROUGH:
            return self._param_is_card_id(pget(self._CARD_ID_PASS_THROUGH[sel]), card_id_vars)
        if sel in ("append", "concat"):
            return self._param_is_card_id(pget("list1") or pget("list"), card_id_vars)
        return False

    def _collect_card_id_vars(self):
        """Fixed-point pass: cache-variable roots whose saveValueInCache value resolves to a
        card ID / list of card IDs sourced from a playCards result or getHandCardsIdsByName."""
        entries = []

        def gather(obj):
            if isinstance(obj, dict):
                svc = obj.get("saveValueInCache")
                if isinstance(svc, list):
                    for e in svc:
                        if isinstance(e, dict) and isinstance(e.get("name"), str):
                            entries.append((e["name"].split(".")[0], e.get("value")))
                for v in obj.values():
                    gather(v)
            elif isinstance(obj, list):
                for v in obj:
                    gather(v)

        gather(self.data)
        card_id_vars = set()
        changed = True
        while changed:
            changed = False
            for root, value in entries:
                if root not in card_id_vars and self._value_is_card_id(value, card_id_vars):
                    card_id_vars.add(root)
                    changed = True
        return card_id_vars

    def _check_get_card_field_scope(self):
        """getCardField only works on a card ID. Card IDs come from:
          (1) a playCards action's RESULT object — so getCardField is valid inside that
              action's saveValueInCache;
          (2) the getHandCardsIdsByName selector, whose entire job is to extract the card
              IDs of a player's hand cards matching a name, precisely so they can be fed to
              getCardField; and
          (3) a cache variable whose value was saved from a playCards result
              ('lastActionResult.cards'), read back later via getCachedValue / a cached ref
              (possibly through pass-through list ops like selectElement/sublist).
        So a getCardField whose 'cardId' arg resolves to any of those is valid anywhere.
        Anywhere else it fails at runtime ('Cannot read properties of undefined (reading id)').
        For a card OBJECT returned by getDeckCards / fetchHandField, use getObjectField instead.
        (Confirmed via Pageant play-test 2026-08-07: getObjectField on a played-card UUID fails
        with 'argument is not valid'; getCardField on a getDeckCards object fails reading 'id'.)"""
        card_id_vars = self._collect_card_id_vars()

        def walk(node, path, in_legal_scope):
            if isinstance(node, dict):
                if not in_legal_scope and node.get("key") == "playCards":
                    for k, v in node.items():
                        walk(v, f"{path}.{k}" if path else k, k == "saveValueInCache")
                    return
                if not in_legal_scope and node.get("selector") == "getCardField":
                    card_id = next((p for p in node.get("params", [])
                                    if isinstance(p, dict) and p.get("name") == "cardId"), None)
                    if not self._param_is_card_id(card_id, card_id_vars):
                        self.err(path or "(root)",
                                 "getCardField only works on a card ID from a playCards RESULT "
                                 "(directly, saved to a cache var, or extracted via "
                                 "getHandCardsIdsByName), so it must appear inside that playCards "
                                 "action's saveValueInCache. For a card OBJECT from getDeckCards / "
                                 "fetchHandField, use getObjectField.")
                for k, v in node.items():
                    walk(v, f"{path}.{k}" if path else k, in_legal_scope)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]", in_legal_scope)
        walk(self.data, "", False)

    # Tags the engine renders as formatting *only* inside createNotification.text.
    # Everywhere else (any other action, and any other field of createNotification)
    # they render as literal text — so we flag them as a warning.
    _HTML_FORMAT_RE = __import__("re").compile(r"<\s*/?\s*(b|br|i)\s*/?\s*>", flags=__import__("re").IGNORECASE)

    def _check_html_in_action_text(self):
        """Only createNotification.text supports text-formatting tags (<br/>, <b>,
        <i>). Every other action — and every other field of createNotification —
        renders these tags as literal characters. Warn on any HTML tag found in
        a string anywhere under a non-allowed payload field. Walks formatString
        format params too, so e.g. formatString("Round <br/> 1") buried inside
        payload.computed.question still gets caught."""
        def find_html(value, path):
            """Yield (path, string) for every preset-flavored string under `value`
            that contains a flagged HTML tag. Descends through nested dicts/lists
            and through selector params with type 'preset' or 'computed' (cached
            params are cache-key strings, not display text)."""
            results = []
            if isinstance(value, str):
                if self._HTML_FORMAT_RE.search(value):
                    results.append((path, value))
            elif isinstance(value, dict):
                if isinstance(value.get("selector"), str):
                    for p in value.get("params", []):
                        if not isinstance(p, dict):
                            continue
                        if p.get("type") in ("preset", "computed"):
                            pname = p.get("name", "?")
                            results.extend(find_html(p.get("value"), f"{path}.{pname}"))
                else:
                    for k, v in value.items():
                        results.extend(find_html(v, f"{path}.{k}"))
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    results.extend(find_html(item, f"{path}[{i}]"))
            return results

        def walk(node, path=""):
            if isinstance(node, dict):
                key = node.get("key")
                if isinstance(key, str):
                    payload = node.get("payload") or {}
                    if isinstance(payload, dict):
                        for section in ("preset", "computed"):
                            sec = payload.get(section)
                            if not isinstance(sec, dict):
                                continue
                            for field, value in sec.items():
                                # The single allowed home for HTML formatting in the
                                # entire action catalog: createNotification.text.
                                if key == "createNotification" and field == "text":
                                    continue
                                hits = find_html(value, f"{path}.payload.{section}.{field}")
                                for hit_path, hit_str in hits:
                                    self.warn(hit_path,
                                              f"'{key}' contains an HTML formatting tag "
                                              f"in {hit_str!r}. Only createNotification.text "
                                              "renders <br/>, <b>, and <i> as formatting — "
                                              "every other action and every other field "
                                              "shows these tags as literal text. Strip the "
                                              "tags (use ' — ' separators for inline lists) "
                                              "or move the prose into a createNotification.text.")
                for k, v in node.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

    # Cached variable names that strongly imply a PLAYER ID (the hand owner), not a deck name.
    # When one of these appears in a `from`/`to`/`deck` field of a card-movement action, the
    # author probably meant to use dealDeck (deck→hand) or recallCards (hand→deck) instead of
    # moveCards (deck↔deck or hand↔hand only).
    SUSPECT_PLAYER_CACHE_NAMES = {
        "clueWriter", "cluegiver", "currentBard", "currentBidder", "currentPlayer",
        "newPlayer", "winner", "bard", "currentRepresentative", "judge", "thinker",
        "host", "currentWinner", "spectator", "waitingSpectator", "actor", "clicker",
        "currentLeader", "leader",
    }

    def _check_card_movement_targets(self):
        """Catch the deck/hand confusion in card-movement actions.

        Engine semantics (from documentation/Players <-> Spectators.pdf):
          • A *hand* is a player's cards (rendered as the bottom-of-screen strip).
          • A *deck* is a pile of cards, typically rendered in the central widget.
          • dealDeck:     deck → hand(s)
          • moveCards:    deck → deck    OR   hand → hand   (NEVER deck → hand or hand → deck)
          • recallCards:  hand(s) → deck
          • createPlayersDecks: creates one DECK per player, named after the player ID
            (so cached player IDs CAN legitimately appear as deck names downstream)

        Two patterns we flag:
          (A) `moveCards`/`createCard` `from`/`to`/`deck` is a PRESET string that doesn't
              match any deck created in this game JSON. The engine throws "deck not found"
              at runtime. Error.
          (B) `moveCards` `from`/`to` is a CACHED reference whose cache-variable name
              implies a player ID (e.g. `clueWriter`). Almost certainly a deck-vs-hand
              mix-up. Warn (we can't be 100% sure without runtime evaluation, but it's
              the right thing 99% of the time).

        Same checks apply to `dealDeck.deck`, `recallCards.deck`, `createCard.deck`.
        Skip (B) when `createPlayersDecks` is anywhere in the document — that action
        legitimately creates decks whose names match cached player IDs.
        """
        decks = self._collect_known_deck_names()
        if not decks:
            return  # No decks created — likely not a card game.

        has_players_decks_action = self._has_action_anywhere("createPlayersDecks")

        def check_deck_field(action, field, path):
            payload = action.get("payload") or {}
            preset = payload.get("preset") or {}
            cached = payload.get("cached") or {}
            # PRESET path: deck name as a literal string.
            if field in preset:
                val = preset[field]
                if isinstance(val, str) and val and val not in decks and not has_players_decks_action:
                    self.err(f"{path}.payload.preset.{field}",
                             f"References unknown deck {val!r}. The engine will throw "
                             f"\"deck not found\" at runtime. Known decks in this game: "
                             f"{sorted(decks)}.")
            # CACHED path: cache-variable name that strongly implies a player ID.
            if field in cached:
                val = cached[field]
                if isinstance(val, str):
                    head = val.split(".")[0]
                    if head in Validator.SUSPECT_PLAYER_CACHE_NAMES:
                        self.warn(f"{path}.payload.cached.{field}",
                                  f"Cached reference {val!r} looks like a player ID, but "
                                  f"this field expects a deck name. moveCards is deck↔deck "
                                  f"or hand↔hand only. To move cards from a deck into a "
                                  f"player's hand use dealDeck; from a player's hand into "
                                  f"a deck use recallCards. (Suppress this warning by "
                                  f"renaming the cache variable to something deck-shaped.)")

        def walk(node, path):
            if isinstance(node, dict):
                key = node.get("key")
                if key in ("moveCards", "createCard"):
                    for f in ("from", "to", "deck"):
                        check_deck_field(node, f, path)
                elif key == "dealDeck":
                    check_deck_field(node, "deck", path)
                elif key == "recallCards":
                    check_deck_field(node, "deck", path)
                for k, v in node.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

    def _collect_known_deck_names(self) -> set:
        """Collect every locally-known deck name from createDeck/createCustomDeck calls.

        For `createDeck`, the LOCAL name is `customName` if provided, otherwise `name`
        (the staging script name). For `createCustomDeck`, the local name is `name`.
        """
        decks: set = set()

        def walk(node):
            if isinstance(node, dict):
                key = node.get("key")
                if key == "createDeck":
                    preset = (node.get("payload") or {}).get("preset") or {}
                    local = preset.get("customName") or preset.get("name")
                    if isinstance(local, str):
                        decks.add(local)
                elif key == "createCustomDeck":
                    preset = (node.get("payload") or {}).get("preset") or {}
                    name = preset.get("name")
                    if isinstance(name, str):
                        decks.add(name)
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        walk(self.data)
        return decks

    def _has_action_anywhere(self, key: str) -> bool:
        found = [False]

        def walk(node):
            if found[0]:
                return
            if isinstance(node, dict):
                if node.get("key") == key:
                    found[0] = True
                    return
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        walk(self.data)
        return found[0]

    # Threshold: a central widget grid with strictly more than this many rows
    # is considered "vertical space at a premium" — image rows would squeeze the
    # board too far. ≤ this many rows ⇒ vertical space is fine, an image row
    # belongs at the bottom to host player hands.
    PREMIUM_ROW_THRESHOLD = 3
    KEYBOARD_ROW_HEIGHT = 170      # image-row height a createKeyboard needs

    @staticmethod
    def _image_row_is_trivial(images_field) -> bool:
        """An image row is 'trivial' (i.e. just a hand-strip spacer) when it shows
        nothing but the canonical 'transparent' placeholder. Anything else
        (real images, computed selectors, etc.) is treated as game-relevant
        content the designer cares about."""
        if isinstance(images_field, list):
            return all(isinstance(x, str) and x == "transparent" for x in images_field)
        return False

    def _check_increase_hand_height_pair(self):
        """Image-row decision (per the cards × vertical-space flowchart):

        Factors:
          (a) Is there a setImagesRow with non-trivial content? (real images vs.
              transparent-only spacer.)
          (b) Do players receive cards they can play? (any dealDeck action.)
          (c) Is vertical space at a premium? (central widget grid has more than
              PREMIUM_ROW_THRESHOLD rows.)

        Rules:
          • Players don't get cards → image row only matters if it's used for
            something game-relevant; transparent spacers should be removed.
          • Players get cards + premium vertical space → omit the image row
            (transparent spacer wastes space; just let hands cover the grid).
          • Players get cards + non-premium vertical space → include a
            setImagesRow tall enough for the hand. Use maxHeight=230 when
            visualSettings.increaseHandHeight is true, otherwise ~140.
        """
        if not isinstance(self.data, dict):
            return
        vs = self.data.get("visualSettings") or {}
        increased = isinstance(vs, dict) and vs.get("increaseHandHeight") is True

        # Walk the JSON once collecting widget row counts, dealDeck presence, and
        # all setImagesRow actions with enough context to classify them.
        max_rows = 0
        has_deal = False
        has_keyboard = False
        rows_collected = []        # list of (preset.maxHeight, preset.images)
        def walk(node):
            nonlocal max_rows, has_deal, has_keyboard
            if isinstance(node, dict):
                key = node.get("key")
                if key == "createKeyboard":
                    has_keyboard = True
                if key == "createGenericCardWidget":
                    preset = (node.get("payload") or {}).get("preset") or {}
                    dims = preset.get("dimensions")
                    # Ludio reads dimensions as [rows, cols] — first element is rows.
                    if isinstance(dims, list) and dims and isinstance(dims[0], int):
                        max_rows = max(max_rows, dims[0])
                elif key == "dealDeck":
                    has_deal = True
                elif key == "setImagesRow":
                    preset = (node.get("payload") or {}).get("preset") or {}
                    rows_collected.append((preset.get("maxHeight"), preset.get("images")))
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
        walk(self.data)

        premium = max_rows > self.PREMIUM_ROW_THRESHOLD
        trivial_rows = [r for r in rows_collected if self._image_row_is_trivial(r[1])]
        real_rows    = [r for r in rows_collected if not self._image_row_is_trivial(r[1])]
        # "Tall enough for the hand": 140 for default hand, 230 when increaseHandHeight=true.
        target_height = 230 if increased else 140
        # A transparent spacer IS the hand strip the non-premium rule asks for, so
        # count every row here (trivial or real) — only its height matters.
        any_tall_enough = any(isinstance(h, (int, float)) and h >= target_height
                              for (h, _img) in rows_collected)

        if has_keyboard:
            # createKeyboard draws under the board, a little taller than an increaseHandHeight
            # hand (Ankit 2026-10-21: Letterbox / Betterbox) — it needs the strip whatever
            # the board's row count, so the premium-board rule below doesn't apply.
            if not any(isinstance(h, (int, float)) and h >= self.KEYBOARD_ROW_HEIGHT
                       for (h, _img) in rows_collected):
                self.warn("setImagesRow",
                          f"The game uses createKeyboard but has no setImagesRow of at least "
                          f"{self.KEYBOARD_ROW_HEIGHT}. The keyboard is a little taller than an "
                          f"increaseHandHeight hand; add setImagesRow(images=['transparent'], "
                          f"maxHeight={self.KEYBOARD_ROW_HEIGHT}) in beforeLoopActions so it "
                          "doesn't cover the board.")
            return

        if not has_deal:
            # Players don't get cards → only complain about transparent spacers
            # that aren't doing anything. Real image rows are intentional.
            if trivial_rows:
                self.warn("setImagesRow",
                          "Found a setImagesRow with images=['transparent'] but the game never "
                          "calls dealDeck — players don't receive cards, so there's nothing for "
                          "the image-row backdrop to host. Remove this stage and let the central "
                          "widget reclaim the vertical space.")
            return

        # has_deal == True from here on.
        if premium:
            # Vertical space is at a premium → omit the image row entirely.
            if trivial_rows:
                self.warn("setImagesRow",
                          f"Central widget has {max_rows} rows (> {self.PREMIUM_ROW_THRESHOLD}) "
                          "— vertical space is at a premium, so the image row should be omitted. "
                          "The transparent setImagesRow is squeezing the board for no game-relevant "
                          "benefit; player hands covering the grid when open is the accepted "
                          "trade-off. Remove the setImagesRow stage and the increaseHandHeight "
                          "visualSetting if you don't need it. (Real, in-game image rows are fine "
                          "to keep — only transparent spacers are flagged here.)")
        else:
            # Not at a premium → expect a properly-sized image row.
            if not any_tall_enough:
                hint_about_flag = (
                    " (increaseHandHeight=true means hand cards are taller and need maxHeight=230)"
                    if increased else
                    " (default hand height — maxHeight ~140 is enough)"
                )
                self.warn("setImagesRow",
                          f"Central widget has only {max_rows} rows so vertical space is NOT at "
                          f"a premium — players' hands need a dedicated image-row strip below the "
                          f"board. Add a setImagesRow with maxHeight={target_height}{hint_about_flag}. "
                          "Without it the hand cards will overlap the central widget when open.")

    def _check_host_display(self):
        """The 'host' cached var is a list of player IDs (used as 'actors' for createVote etc.).
        When the host is shown in a notification or other string context, it must be converted
        to player names via getPlayerNamesByIds first — otherwise players see raw user IDs.

        We catch the common bug: listToString called with list = cached:host (no name
        conversion in between)."""
        def walk(node, path=""):
            if isinstance(node, dict):
                if node.get("selector") == "listToString":
                    for p in node.get("params", []):
                        if not (isinstance(p, dict) and p.get("name") == "list"):
                            continue
                        if p.get("type") == "cached" and p.get("value") == "host":
                            self.err(path,
                                     "listToString is being called on cached:host directly — "
                                     "this displays raw player IDs in the message. Wrap host in "
                                     "getPlayerNamesByIds first: "
                                     "listToString(getPlayerNamesByIds(cached:host)). "
                                     "See emeralds.json's welcome notification for the canonical pattern.")
                for k, v in node.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")
        walk(self.data, "")

    # Standard avatar for the default "player" role across all card-style games.
    STANDARD_PLAYER_AVATAR = "https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp"

    def _check_custom_deck_public(self):
        """A createCustomDeck must have preset.public = true IF the deck is ever used as
        one of the selectable decks of a selectCentralWidgetDeck action — that's the case
        where the player has to click the deck. Being a target of a playCards action does
        NOT require public:true (the cards just land there; the player doesn't click it).

        We can only resolve static deck names. For computed deck names (formatString),
        we extract the literal prefix (everything before the first `(`) and match createCustomDeck
        names by prefix. Cached references (e.g. cached.decks = "selectableDecks") cannot be
        traced — those decks slip past this check, so set public:true defensively when you
        reference a deck via a cache var.
        """
        # Step 1: collect static deck names + prefix patterns that must be public.
        required_static = set()
        required_prefixes = set()

        def extract_prefix_from_formatstring(value):
            """If `value` is a {selector: formatString, params: [{name:'format', type:'preset', value:'foo_($1)'}, ...]},
            return the literal prefix 'foo_'. Otherwise None."""
            if not (isinstance(value, dict) and value.get("selector") == "formatString"):
                return None
            for p in value.get("params", []):
                if isinstance(p, dict) and p.get("name") == "format" and p.get("type") == "preset":
                    fmt = p.get("value")
                    if isinstance(fmt, str) and "(" in fmt:
                        prefix = fmt.split("(", 1)[0]
                        if prefix:
                            return prefix
            return None

        def collect_target(node):
            if isinstance(node, dict):
                if node.get("key") == "selectCentralWidgetDeck":
                    payload = node.get("payload", {}) or {}
                    preset_decks = (payload.get("preset", {}) or {}).get("decks")
                    computed_decks = (payload.get("computed", {}) or {}).get("decks")
                    if isinstance(preset_decks, list):
                        for d in preset_decks:
                            if isinstance(d, str):
                                required_static.add(d)
                    if computed_decks:
                        pfx = extract_prefix_from_formatstring(computed_decks)
                        if pfx:
                            required_prefixes.add(pfx)
                for v in node.values():
                    collect_target(v)
            elif isinstance(node, list):
                for v in node:
                    collect_target(v)

        collect_target(self.data)

        # Step 2: walk createCustomDeck and require public:true for matches.
        def name_matches(name):
            if not isinstance(name, str):
                return False
            if name in required_static:
                return True
            return any(name.startswith(p) for p in required_prefixes)

        def check(obj, path):
            if isinstance(obj, dict):
                if obj.get("key") == "createCustomDeck":
                    payload = obj.get("payload", {}) or {}
                    preset = payload.get("preset", {}) or {}
                    computed = payload.get("computed", {}) or {}
                    if preset.get("public") is not True:
                        # Resolve the deck's name. Static name in preset.name; or computed.name
                        # which we try to resolve to a prefix via formatString.
                        name = preset.get("name")
                        is_required = False
                        if isinstance(name, str):
                            is_required = name_matches(name)
                        else:
                            # computed.name → derive prefix and check overlap with required_prefixes
                            pfx = extract_prefix_from_formatstring(computed.get("name"))
                            if pfx and any(pfx.startswith(rp) or rp.startswith(pfx) for rp in required_prefixes):
                                is_required = True
                            # Also: if there's a static-match required_static name matching the deck's
                            # static suffix we can't easily check — skip.
                        if is_required:
                            self.err(path,
                                     f"createCustomDeck for {name!r} must have preset.public = true "
                                     "— this deck is one of the selectCentralWidgetDeck decks, "
                                     "so players need to be able to click it. Without public:true "
                                     "the deck won't render as clickable.")
                for k, v in obj.items():
                    check(v, f"{path}.{k}" if path else k)
            elif isinstance(obj, list):
                for i, v in enumerate(obj):
                    check(v, f"{path}[{i}]")

        check(self.data, "")

    def _check_card_game_setup(self):
        """If the game deals cards to players (any dealDeck action exists), the central
        widget must get vertical space via changeLayout(direction='VERTICAL') so the
        hand strip sits below the board. (The showAllPlayersHands decision is a separate
        UX choice handled by _check_show_all_hands_decision; setImagesRow handling lives
        in _check_increase_hand_height_pair.)
        """
        has_deal = {"v": False}
        layout_ok = {"v": False}

        def scan(node):
            if isinstance(node, dict):
                key = node.get("key")
                if key == "dealDeck":
                    has_deal["v"] = True
                elif key == "changeLayout":
                    preset = (node.get("payload") or {}).get("preset", {}) or {}
                    if preset.get("direction") == "VERTICAL":
                        layout_ok["v"] = True
                for v in node.values():
                    scan(v)
            elif isinstance(node, list):
                for v in node:
                    scan(v)
        scan(self.data)

        if not has_deal["v"]:
            return  # Not a card-dealing game; nothing to check.

        if not layout_ok["v"]:
            self.warn("gameLoop / beforeLoopActions",
                      "Card-dealing game is missing a 'changeLayout' action with "
                      "direction='VERTICAL'. Without it the central widget doesn't get "
                      "vertical space and player hands don't sit below the board. Copy "
                      "from hearts.json (changeLayout HIGHLIGHT/VERTICAL/35-50% after "
                      "dealDeck).")

    def _check_show_all_hands_decision(self):
        """showAllPlayersHands forces every player's hand UI open by default. It is NOT
        a "let players see their cards" requirement — players can always tap their
        own hand strip to open it. It's also unrelated to showHand, which takes
        from/to and lets `to` see `from`'s cards by hovering over them (a hidden-info
        reveal mechanism, not a UI default).

        The decision mirrors the cards × vertical-space-premium flowchart:
          - Non-premium central widget (≤ PREMIUM_ROW_THRESHOLD rows) + dealDeck →
            USE showAllPlayersHands. Trick-taking / standard card UX wants hands
            visible by default; without it players have to tap every round.
          - Premium central widget (> PREMIUM_ROW_THRESHOLD rows) + dealDeck →
            AVOID showAllPlayersHands. Forcing all hands open squeezes the board;
            let players tap to open, or use showPlayersHands for the active player only.

        Carveout: games that intentionally hide hands from opposing teams
        (e.g. Cops & Robbers, where Robbers' stash hands stay secret) skip
        showAllPlayersHands deliberately and will not match either side of the
        rule — suppress the warning manually in that case.
        """
        has_deal = False
        has_show_all = False
        show_all_path = None
        max_rows = 0

        def walk(node, path):
            nonlocal has_deal, has_show_all, show_all_path, max_rows
            if isinstance(node, dict):
                key = node.get("key")
                if key == "dealDeck":
                    has_deal = True
                elif key == "showAllPlayersHands":
                    if not has_show_all:
                        show_all_path = path
                    has_show_all = True
                elif key == "createGenericCardWidget":
                    preset = (node.get("payload") or {}).get("preset") or {}
                    dims = preset.get("dimensions")
                    if isinstance(dims, list) and dims and isinstance(dims[0], int):
                        max_rows = max(max_rows, dims[0])
                for k, v in node.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

        if not has_deal:
            return  # Not a card-dealing game; nothing to check.

        premium = max_rows > self.PREMIUM_ROW_THRESHOLD

        if premium and has_show_all:
            self.warn(show_all_path or "showAllPlayersHands",
                      f"showAllPlayersHands fires but central widget has {max_rows} rows "
                      f"(> {self.PREMIUM_ROW_THRESHOLD}) — vertical space is at a premium, "
                      "so forcing every player's hand open will squeeze the board. Remove "
                      "this action; players can tap their hand UI to open it themselves, "
                      "or use showPlayersHands(userIds=...) to open only the active "
                      "player's hand when it's their turn.")
        elif not premium and not has_show_all:
            self.warn("gameLoop / beforeLoopActions",
                      f"Card-dealing game with {max_rows or 0} central widget row(s) "
                      f"(<= {self.PREMIUM_ROW_THRESHOLD}) has no showAllPlayersHands. "
                      "Vertical space is NOT at a premium here, so the UX default is "
                      "all hands visible — without showAllPlayersHands players have to "
                      "tap to open their hand every round. Add showAllPlayersHands after "
                      "dealDeck. (Suppress only if the game intentionally hides hands "
                      "from opposing teams — e.g. Cops & Robbers, where Robbers' stash "
                      "hands stay secret.)")

    def _check_roles(self):
        """gameInitOptions must declare a 'roles' list with at least one entry that has
        roleInfo.id and roleInfo.name. Teams can reference role ids in their 'roles' field."""
        init = self.data.get("gameInitOptions")
        if not isinstance(init, dict):
            return
        roles = init.get("roles")
        if not isinstance(roles, list) or not roles:
            self.err("gameInitOptions",
                     "Missing 'roles' list — every game needs at least one role under "
                     "gameInitOptions.roles. Each entry should be "
                     "{\"roleInfo\": {\"id\": ..., \"name\": ..., \"team\": ...}, \"isDefaultRole\": true/false, \"isRequired\": true/false}. "
                     "Copy the pattern from roundabout.json or enigma.json.")
            return
        for i, r in enumerate(roles):
            if not isinstance(r, dict):
                self.err(f"gameInitOptions.roles[{i}]", "Role must be an object.")
                continue
            info = r.get("roleInfo")
            if not isinstance(info, dict):
                self.err(f"gameInitOptions.roles[{i}]", "Role missing required 'roleInfo' object.")
                continue
            for f in ("id", "name"):
                if f not in info:
                    self.err(f"gameInitOptions.roles[{i}].roleInfo", f"missing required field '{f}'.")
            # The standard 'player' role across all card-style games uses the canonical avatar.
            if info.get("id") == "player":
                avatar = info.get("avatar")
                if avatar != self.STANDARD_PLAYER_AVATAR:
                    self.err(f"gameInitOptions.roles[{i}].roleInfo",
                             f"The default 'player' role must use the standard avatar "
                             f"({self.STANDARD_PLAYER_AVATAR}). Got: {avatar!r}. "
                             "Every game with a 'player' role should reuse this image so "
                             "the look stays consistent across the catalog.")

        # useDefaultRoles ↔ isDefaultRole consistency: when useDefaultRoles is true the engine
        # automatically assigns the role flagged isDefaultRole=true to every player at game
        # start. When it's false/missing, the game must instead define role presets and
        # NO role should carry isDefaultRole=true — otherwise the flag is silently ignored
        # while the rest of the JSON assumes a default exists.
        use_default = init.get("useDefaultRoles") is True
        default_roles = [
            i for i, r in enumerate(roles)
            if isinstance(r, dict) and r.get("isDefaultRole") is True
        ]
        if use_default and len(default_roles) == 0:
            self.err("gameInitOptions",
                     "`useDefaultRoles: true` but no role has `isDefaultRole: true`. With "
                     "useDefaultRoles enabled, exactly one role must be flagged as the default — "
                     "the engine assigns it to every player at game start. Either set "
                     "`isDefaultRole: true` on the canonical player role, or remove "
                     "`useDefaultRoles: true` and define role presets instead.")
        if use_default and len(default_roles) > 1:
            ids = [roles[i].get("roleInfo", {}).get("id") for i in default_roles]
            self.err("gameInitOptions",
                     f"`useDefaultRoles: true` but {len(default_roles)} roles are flagged "
                     f"`isDefaultRole: true` ({ids}). Exactly one default role is allowed — "
                     "the engine only assigns one role at game start.")
        if not use_default and len(default_roles) > 0:
            ids = [roles[i].get("roleInfo", {}).get("id") for i in default_roles]
            self.err("gameInitOptions",
                     f"Role(s) {ids} have `isDefaultRole: true` but `useDefaultRoles` is not "
                     "true. The default-role flag is only meaningful when `useDefaultRoles: true` "
                     "is set on gameInitOptions. Either flip useDefaultRoles to true (the engine "
                     "will then auto-assign the flagged role at game start) or drop the "
                     "isDefaultRole flag and define role presets instead.")

    def _check_create_deck_pattern(self):
        """createDeck.name must refer to a real staging deck (the script.name of a cards JSON
        uploaded via /api/deck), NOT the local name you want to give the imported deck. To
        rename it locally, use 'customName'. The most common mistake: passing the SET name
        as 'name' — that only works when the staging deck happens to be named the same as
        the set, which is rare.

        Heuristic check: if a sibling <game>_cards.json file exists in the same directory,
        verify each createDeck.name matches the script.name of that cards file. (If you have
        multiple cards files or use shared decks like classic_cards, the check is silently
        skipped because we don't know which deck is the intended source.)
        """
        if not getattr(self, "_source_path", None):
            return
        import os
        game_path = self._source_path
        if not game_path.endswith(".json"):
            return
        cards_path = game_path[:-5] + "_cards.json"
        if not os.path.exists(cards_path):
            return
        try:
            with open(cards_path) as f:
                cards_doc = json.load(f)
        except (json.JSONDecodeError, OSError):
            return
        expected_name = cards_doc.get("name")
        if not isinstance(expected_name, str):
            return

        def walk(node, path):
            if isinstance(node, dict):
                if node.get("key") == "createDeck":
                    preset = (node.get("payload") or {}).get("preset") or {}
                    name = preset.get("name")
                    cached = (node.get("payload") or {}).get("cached") or {}
                    if isinstance(name, str) and name != expected_name and name not in (cached.get("name"), ):
                        self.err(path,
                                 f"createDeck.name = {name!r} does not match the script.name "
                                 f"({expected_name!r}) of the sibling {os.path.basename(cards_path)}. "
                                 f"The 'name' field must reference the staging deck's name. "
                                 f"To rename the imported deck locally, use 'customName' (and put "
                                 f"the actual deck name in 'name').")
                for k, v in node.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

    def _find_entries_named(self, obj: Any, target_name: str, path: str = "") -> list:
        """Recursively find all saveValueInCache entries with the given name."""
        results = []
        if isinstance(obj, dict):
            svc = obj.get("saveValueInCache")
            if isinstance(svc, list):
                for i, entry in enumerate(svc):
                    if isinstance(entry, dict) and entry.get("name") == target_name:
                        results.append((f"{path}.saveValueInCache[{i}]" if path else f"saveValueInCache[{i}]", entry))
            for k, v in obj.items():
                results.extend(self._find_entries_named(v, target_name, f"{path}.{k}" if path else k))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                results.extend(self._find_entries_named(v, target_name, f"{path}[{i}]"))
        return results

    def _check_host_snippet(self):
        """
        Every saveValueInCache entry named 'host' must resolve to
        "the host if they're an active player, else the first player".

        Checked SEMANTICALLY (by shape), not by verbatim equality, so
        functionally-equivalent variants pass: the player list may be the cached
        'players' var OR allPlayers(), and the fallback first-player may be
        players[0] / 'players.0' OR selectElement(<players>, 0). A rigid verbatim
        match here produced false "must use the canonical snippet" errors on
        perfectly correct games (e.g. Pitfall) — brittle to legitimate refactors.
        """
        def sel(node):
            return node.get("selector") if isinstance(node, dict) else None

        def has_sel(node, name):
            if isinstance(node, dict):
                if node.get("selector") == name:
                    return True
                return any(has_sel(v, name) for v in node.values())
            if isinstance(node, list):
                return any(has_sel(v, name) for v in node)
            return False

        for path, entry in self._find_entries_named(self.data, "host"):
            val = entry.get("value")
            params = val.get("params", []) if isinstance(val, dict) else []
            by = {p.get("name"): p.get("value") for p in params if isinstance(p, dict)}
            cond, then, els = by.get("condition"), by.get("thenValue"), by.get("elseValue")
            ok = (
                sel(val) == "ifElse"
                and sel(cond) == "contains" and has_sel(cond, "getHostPlayerId")
                and sel(then) == "createList" and has_sel(then, "getHostPlayerId")
                and sel(els) == "createList"
            )
            if not ok:
                self.err(path,
                         "Cache variable 'host' must resolve to host-if-player-else-first-player: "
                         "ifElse(contains(<players>, getHostPlayerId()), "
                         "createList(getHostPlayerId()), createList(<first player>)). "
                         "The player list may be cached 'players' or allPlayers(); the fallback may "
                         "be players[0] or selectElement(<players>, 0).")

    def _check_widget_visibility(self):
        """
        Walk actions in document/execution order and track the central card widget's
        visibility state. Error if playCards or selectCentralWidgetDeck fires when the
        widget has never been created or is currently hidden (removeWidget without restoreWidget).
        Also warn if createVote/createInput fires while the central widget is visible —
        votes and inputs almost always need the widget hidden first so the prompt UI
        isn't competing with the central card area; hide → vote/input → restore.
        """
        state = {"visible": None}  # None=never created, False=hidden, True=visible

        def visit(action, path):
            key = action.get("key") if isinstance(action, dict) else None
            if key == "createGenericCardWidget":
                state["visible"] = True
            elif key == "removeWidget" and state["visible"] is True:
                state["visible"] = False
            elif key == "restoreWidget":
                state["visible"] = True
            elif key in ("playCards", "selectCentralWidgetDeck", "createCardVote"):
                if state["visible"] is None:
                    self.err(path, f"'{key}' fires but createGenericCardWidget was never called before "
                             "this point. Create the central widget before using this action.")
                elif not state["visible"]:
                    self.err(path, f"'{key}' fires but the central widget is currently hidden — "
                             "removeWidget was called without a subsequent restoreWidget. "
                             "Call restoreWidget before this action.")
            elif key == "createKeyboard" and state["visible"] is not True:
                # The keyboard is drawn beside the central widget; with no board on
                # screen there is nothing to keep visible, and createInput is the
                # plain text box for that case.
                where = ("was never created" if state["visible"] is None
                         else "is hidden (removeWidget without restoreWidget)")
                self.warn(path, f"'createKeyboard' fires but the central widget {where}. "
                          "The keyboard exists to keep the board visible while players type; "
                          "restoreWidget first, or use createInput if no board is needed.")
            elif key in ("createVote", "createInput") and state["visible"] is True:
                self.warn(path, f"'{key}' fires while the central card widget is visible. "
                          "Vote/input prompts usually want the widget hidden first so the "
                          "prompt UI isn't competing with the central card area. Pattern: "
                          "removeWidget → createVote/createInput → restoreWidget. "
                          "If this is a vote where an actor picks ANOTHER PLAYER, use "
                          "createCardVote instead — it's built to keep the card board visible "
                          "while voting at players. If players should TYPE while seeing the "
                          "board, use createKeyboard (same fields as createInput). "
                          "(Ignore if this game genuinely wants both visible.)")

        def visit_flat(actions, base_path):
            if not isinstance(actions, list):
                return
            for i, item in enumerate(actions):
                if isinstance(item, dict):
                    visit(item, f"{base_path}[{i}]")

        def visit_groups(groups, base_path):
            if not isinstance(groups, list):
                return
            for i, group in enumerate(groups):
                gp = f"{base_path}[{i}]"
                if isinstance(group, dict):
                    visit_flat(group.get("actions", []), f"{gp}.actions")
                elif isinstance(group, list):
                    visit_groups(group, gp)

        visit_flat(self.data.get("beforeLoopActions", []), "beforeLoopActions")
        visit_groups(self.data.get("gameLoop", []), "gameLoop")
        visit_flat(self.data.get("postGameActions", []), "postGameActions")

    def _check_timing_fields(self):
        init = self.data.get("gameInitOptions")
        if not isinstance(init, dict):
            return
        found = [f for f in ("time", "timePerPlayer", "timePerRound") if f in init]
        if len(found) == 0:
            self.err("gameInitOptions",
                     "Missing timing field — must have exactly one of: time, timePerPlayer, timePerRound")
        elif len(found) > 1:
            self.err("gameInitOptions",
                     f"Multiple timing fields found {found} — must have exactly one of: "
                     "time, timePerPlayer, timePerRound")

    # Policy since 2026-11-26 (Ankit): games have NO in-game tutorial. The rules live in the
    # Quick Rules carousel (setup.quickRules), which anyone can open during the call. These two
    # checks now flag tutorial machinery instead of requiring it;
    # scripts/remove_tutorials/remove_tutorials.py strips it.
    def _check_tutorial_pattern(self):
        """Error if beforeLoopActions still asks who needs the tutorial."""
        bla = self.data.get("beforeLoopActions", [])
        if not isinstance(bla, list):
            return
        for i, action in enumerate(bla):
            if not isinstance(action, dict):
                continue
            svc_names = {e.get("name") for e in action.get("saveValueInCache", []) if isinstance(e, dict)}
            if {"learners", "tutorial"} & svc_names and action.get("key") in ("createMixVote", "createVote"):
                self.err(f"beforeLoopActions[{i}]",
                         "Tutorial vote found. Games no longer have in-game tutorials (Quick Rules "
                         "replace them, 2026-11-26): remove it with scripts/remove_tutorials/remove_tutorials.py.")
                return

    def _check_tutorial_group(self):
        """Error if a gameLoop group is gated on the 'tutorial' flag."""
        game_loop = self.data.get("gameLoop", [])
        if not isinstance(game_loop, list):
            return
        for i, g in enumerate(game_loop):
            if isinstance(g, dict) and self._skip_refs_tutorial(g.get("skipCondition")):
                self.err(f"gameLoop[{i}]",
                         "Tutorial group found (skipCondition reads 'tutorial'). Games no longer have "
                         "in-game tutorials; Quick Rules replace them. Remove it.")
                return

    def _check_end_of_round_vote(self):
        """End-of-round play-again vote must use the standard emeralds targets and saveValueInCache.
        Only enforced when the vote already uses the emeralds pattern (saves 'reset' as well as 'playAgain')."""
        actual = self._find_end_of_round_vote_in(self.data)
        if actual is None:
            return  # Not a rounds-based game; skip

        # Only apply checks if the game claims to follow the emeralds pattern
        # (saves both playAgain and reset — games with different mechanisms are exempt)
        svc_names = {e.get("name") for e in actual.get("saveValueInCache", []) if isinstance(e, dict)}
        if "reset" not in svc_names:
            return  # Different play-again mechanism; skip

        # Per-game exception: Interference deliberately renames the two non-quit targets
        # to "Reset scores, shuffle teams" / "Keep scores, keep teams" because choosing
        # to keep scores also keeps teams (no reshuffle that round). The renamed targets
        # propagate into the saveValueInCache 'reset' lookup string, so both checks
        # below would fire — skip them for this game only.
        # Betterbox (2026-10-05) uses the same keep-teams / shuffle-teams labels.
        source_basename = os.path.basename(self._source_path) if getattr(self, "_source_path", None) else ""
        if source_basename in ("interference.json", "betterbox.json"):
            return

        # Check 1: targets must be exactly the three standard options.
        # Targets may be hoisted into gameInitOptions.strings (the strings/variants feature),
        # in which case they live at payload.cached.targets as a strings-var name -> resolve it.
        payload = actual.get("payload", {}) or {}
        targets = (payload.get("preset", {}) or {}).get("targets")
        if targets is None:
            cached_key = (payload.get("cached", {}) or {}).get("targets")
            if isinstance(cached_key, str):
                strings = (self.data.get("gameInitOptions", {}) or {}).get("strings")
                if isinstance(strings, dict):
                    for _variant, _mapping in strings.items():
                        if isinstance(_mapping, dict) and cached_key in _mapping:
                            targets = _mapping[cached_key]
                            break
        expected_targets = ["Reset scores", "Keep scores", "I'M SO DONE"]
        if targets != expected_targets:
            self.err("gameLoop (end-of-round host vote)",
                     f"End-of-round vote 'targets' must be exactly {expected_targets}. "
                     f"Got: {targets}. Copy the vote verbatim from emeralds.json.")

        # Check 2: saveValueInCache logic must match emeralds exactly
        ref_data = self._get_emeralds()
        if ref_data:
            ref = self._find_end_of_round_vote_in(ref_data)
            if ref is not None:
                actual_svc = actual.get("saveValueInCache")
                ref_svc = ref.get("saveValueInCache")
                norm = self._strip_end_of_round_svc_hoistable
                a_norm = [norm(e) for e in actual_svc] if isinstance(actual_svc, list) else actual_svc
                r_norm = [norm(e) for e in ref_svc] if isinstance(ref_svc, list) else ref_svc
                if a_norm != r_norm:
                    self.err("gameLoop (end-of-round host vote)",
                             "End-of-round vote saveValueInCache (playAgain/reset logic) does not match "
                             "the emeralds.json reference. Copy it verbatim from emeralds.json.")

    def _check_post_game_notification(self):
        """For individual games, the postGameActions winner notification must use the standard structure."""
        if "winCondition" in self.data:
            return  # Team game — allow variety in the winner announcement
        if "playersWinCondition" not in self.data:
            return
        actual, actual_path = None, None
        for i, action in enumerate(self.data.get("postGameActions", [])):
            if isinstance(action, dict) and action.get("key") == "createNotification":
                actual, actual_path = action, f"postGameActions[{i}]"
                break
        if actual is None:
            return

        # The header must handle ties. Two acceptable patterns:
        #   (A) Player-name pattern (Emeralds): formatString using cached 'winner' as arg1
        #       and an ifElse for 'wins'/'share the win' as arg2.
        #   (B) Team / custom pattern: header is an ifElse selector at the top level (so the
        #       branches inherently choose between two winners and a tie message).
        header = (actual.get("payload", {}).get("computed", {}) or {}).get("header")
        ok = False
        if isinstance(header, dict):
            sel = header.get("selector")
            if sel == "formatString":
                params_by_name = {p.get("name"): p for p in header.get("params", []) if isinstance(p, dict)}
                arg1 = params_by_name.get("arg1", {})
                arg2 = params_by_name.get("arg2", {})
                arg1_ok = arg1.get("type") == "cached" and arg1.get("value") == "winner"
                arg2_val = arg2.get("value") if isinstance(arg2, dict) else None
                arg2_ok = isinstance(arg2_val, dict) and arg2_val.get("selector") == "ifElse"
                ok = arg1_ok and arg2_ok
            elif sel == "ifElse":
                # Team-style winner text built from an ifElse on team scores. Trust that the
                # author handled ties in the elseValue (which should itself be an ifElse or
                # a literal tie string).
                ok = True

        if not ok:
            self.warn(actual_path,
                     "postGameActions winner notification header should handle ties. Two acceptable "
                     "patterns: (A) Emeralds-style — formatString using cached 'winner' as arg1 "
                     "and an ifElse for 'wins'/'share the win' as arg2. (B) Team-style — a top-level "
                     "ifElse selector whose branches choose between team-win strings and a tie message. "
                     "(A game may legitimately handle ties in the body text instead — hence a warning, not an error.)")

    # ── Helpers for the type-consistency checks ───────────────────────────────

    @staticmethod
    def _is_preset_value(v: Any) -> bool:
        """True if v is a valid preset value: scalar, or a list/dict built from scalars.
        A dict that contains a 'selector' key is a computed/selector object, not a preset."""
        if isinstance(v, (str, int, float, bool)) or v is None:
            return True
        if isinstance(v, dict):
            if "selector" in v:
                return False  # this is a selector/computed object
            return all(Validator._is_preset_value(val) for val in v.values())
        if isinstance(v, list):
            return all(Validator._is_preset_value(item) for item in v)
        return False

    def _collect_gameinit_cache_names(self) -> tuple:
        """Names the engine writes into cache from gameInitOptions before the game
        loop runs, so they are valid cached references without a saveValueInCache:
          - configVariables[].name  → host-config values (scalars)
          - strings[<variant>][<var>] → the chosen variant's strings (Android
            strings.xml-style). At game start the host picks a variant and every
            variable in strings[variant] is written to cache under its var name.
        Returns (names:set, types:dict[name -> 'list'|'scalar'|'unknown'])."""
        names: set = set()
        types: dict = {}
        if not isinstance(self.data, dict):
            return names, types
        gio = self.data.get("gameInitOptions")
        if not isinstance(gio, dict):
            return names, types
        cfg = gio.get("configVariables")
        if isinstance(cfg, list):
            for entry in cfg:
                if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                    root = entry["name"].split(".")[0]
                    names.add(root)
                    types[root] = "scalar"
        strings = gio.get("strings")
        if isinstance(strings, dict):
            for variant, mapping in strings.items():
                if not isinstance(mapping, dict):
                    continue
                for vname, val in mapping.items():
                    if not isinstance(vname, str):
                        continue
                    root = vname.split(".")[0]
                    names.add(root)
                    shape = "list" if isinstance(val, list) else (
                        "scalar" if isinstance(val, (str, int, float, bool)) else "unknown")
                    if root in types and types[root] != shape:
                        types[root] = "unknown"
                    else:
                        types.setdefault(root, shape)
        return names, types

    def _collect_cache_names(self, obj: Any) -> set:
        """Walk the whole document and collect every name saved via saveValueInCache."""
        names: set = set()
        if isinstance(obj, dict):
            svc = obj.get("saveValueInCache")
            if isinstance(svc, list):
                for entry in svc:
                    if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                        # Store the root name (e.g. "players" from "players.0")
                        names.add(entry["name"].split(".")[0])
            for v in obj.values():
                names.update(self._collect_cache_names(v))
        elif isinstance(obj, list):
            for item in obj:
                names.update(self._collect_cache_names(item))
        return names

    def _check_strings_not_overwritten(self):
        """Every variable defined in gameInitOptions.strings is loaded into cache
        at game start (when the host picks a variant). If that same name is ALSO
        written via saveValueInCache during play, the write CLOBBERS the strings
        value — the classic 'playAgain' bug, where a strings copy key ("PLAY
        AGAIN?") collided with a boolean `playAgain` saved during the round, so
        the play-again vote's title rendered as `true`/`false`.

        Rule: a strings variable name must never also be a saveValueInCache
        target. Name strings copy keys so they can't collide with a gameplay
        variable (e.g. `playAgainTitle` instead of `playAgain`)."""
        gio = self.data.get("gameInitOptions")
        if not isinstance(gio, dict):
            return
        strings = gio.get("strings")
        if not isinstance(strings, dict):
            return
        # strings variable names (root) -> a variant that defines it (for the message)
        strings_names: dict = {}
        for variant, mapping in strings.items():
            if isinstance(mapping, dict):
                for k in mapping:
                    if isinstance(k, str):
                        strings_names.setdefault(k.split(".")[0], variant)
        svc_names = self._collect_cache_names(self.data)
        for name in sorted(strings_names):
            if name in svc_names:
                self.err("gameInitOptions.strings",
                         f"strings variable '{name}' is also written via saveValueInCache during the "
                         f"game, so its strings value (loaded at game start when the host picks a "
                         f"variant) gets OVERWRITTEN — the 'playAgain' collision bug. Rename the "
                         f"strings key (e.g. '{name}Title' or '{name}Text') so it can't collide with "
                         f"a gameplay variable, and update the places that read it.")

    def _classify_cache_value(self, value: Any) -> str:
        """Return 'list', 'scalar', or 'unknown' for a saveValueInCache value."""
        if isinstance(value, list):
            return "list"
        if isinstance(value, dict):
            sel_name = value.get("selector")
            if sel_name in _LIST_RETURNING_SELECTORS:
                return "list"
            if sel_name in _SCALAR_RETURNING_SELECTORS:
                return "scalar"
            return "unknown"
        return "scalar"  # string/number/bool literal

    def _collect_cache_types(self, obj: Any, out: dict):
        """Pre-pass: build a {cache_name: 'list'|'scalar'|'unknown'} map from every
        saveValueInCache entry. If the same name gets assigned different shapes,
        the result is 'unknown'."""
        if isinstance(obj, dict):
            svc = obj.get("saveValueInCache")
            if isinstance(svc, list):
                for entry in svc:
                    if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                        root = entry["name"].split(".")[0]
                        shape = self._classify_cache_value(entry.get("value"))
                        if root in out and out[root] != shape:
                            out[root] = "unknown"
                        else:
                            out[root] = shape
            for v in obj.values():
                self._collect_cache_types(v, out)
        elif isinstance(obj, list):
            for item in obj:
                self._collect_cache_types(item, out)

    def _check_cached_ref(self, ref: str, path: str):
        """Verify that the root variable of a cache reference was actually saved to cache."""
        root = ref.split(".")[0].split("[")[0]
        if root in self.cache_vars:
            return
        # 'winner' is set by winCondition / playersWinCondition and is only valid in postGameActions
        if root == "winner" and path.startswith("postGameActions"):
            return
        self.err(path, f"Cached reference '{ref}' uses root variable '{root}' which was never "
                       f"saved to cache and is not a built-in Ludio variable. "
                       f"Check for a typo or a missing saveValueInCache entry.")

    def _walk(self, obj: Any, path: str):
        if isinstance(obj, dict):
            if "selector" in obj and isinstance(obj["selector"], str):
                self._check_selector(obj, path)
            if "key" in obj and isinstance(obj["key"], str):
                self._check_action(obj, path)
                self._check_structural(obj, path)
            if "name" in obj and "actions" in obj and "key" not in obj:
                self._check_action_group(obj, path)
            if "skipCondition" in obj:
                self._check_skip_condition_shape(obj["skipCondition"], f"{path}.skipCondition")

            # Free vars must never be saved to cache under their own name
            svc = obj.get("saveValueInCache")
            if isinstance(svc, list):
                for i, entry in enumerate(svc):
                    if isinstance(entry, dict):
                        name = entry.get("name")
                        if name in FREE_VARS_NO_SAVE:
                            self.err(f"{path}.saveValueInCache[{i}]",
                                     f"'{name}' is a free engine variable — it is provided automatically "
                                     f"by Ludio and must never be saved to cache. "
                                     f"Remove this saveValueInCache entry.")
                        # The 'value' field on a saveValueInCache entry must be either a
                        # literal (string/number/bool/list/dict-without-selector) or a
                        # selector object {"selector": ..., "params": [...]}. A param-shape
                        # dict ({"name": ..., "type": ..., "value": ...}) is meant for
                        # selector params and silently breaks at runtime when used as a
                        # cache value.
                        if "value" in entry and isinstance(entry["value"], dict):
                            v = entry["value"]
                            looks_like_param = ("type" in v and v.get("type") in VALID_PARAM_TYPES
                                                and "selector" not in v
                                                and "value" in v
                                                and "name" in v)
                            if looks_like_param:
                                self.err(f"{path}.saveValueInCache[{i}]",
                                         f"'value' for cache variable '{name}' looks like a param dict "
                                         f"(type={v.get('type')!r}, value={v.get('value')!r}). "
                                         "saveValueInCache values must be either a literal "
                                         "(string/number/bool/list) or a selector object "
                                         '{"selector": ..., "params": [...]}. To copy from another '
                                         "cached variable, wrap with getCachedValue: "
                                         '{"selector": "getCachedValue", '
                                         '"params": [{"name": "name", "type": "preset", "value": "<src>"}]}.')

            for k, v in obj.items():
                self._walk(v, f"{path}.{k}" if path else k)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                self._walk(v, f"{path}[{i}]")

    def _param_names(self, params: list, path: str) -> List[str]:
        names = []
        for i, p in enumerate(params):
            pp = f"{path}.params[{i}]"
            if not isinstance(p, dict):
                self.err(pp, "Param must be a JSON object"); continue
            if "name" not in p:
                self.err(pp, "Param missing 'name' field"); continue

            ptype = p.get("type")
            pval  = p.get("value")
            pname = p["name"]

            if "type" not in p:
                self.err(pp, "Param missing 'type' field")
            elif ptype not in VALID_PARAM_TYPES:
                self.err(pp, f"Param type '{ptype}' is invalid — must be preset, cached, or computed")

            if "value" not in p:
                self.err(pp, "Param missing 'value' field")

            # ── Type-value consistency ────────────────────────────────────────
            if ptype in VALID_PARAM_TYPES and "value" in p:
                if ptype == "preset":
                    if not self._is_preset_value(pval):
                        self.err(pp, f"Param '{pname}' has type='preset' but value is not a preset value "
                                     f"(got {repr(pval)[:80]}). Preset values are strings, numbers, booleans, "
                                     f"lists, or dicts — not selector objects. "
                                     f"Did you mean type='computed'?")
                elif ptype == "cached":
                    if not isinstance(pval, str):
                        self.err(pp, f"Param '{pname}' has type='cached' but value is not a string "
                                     f"(got {repr(pval)[:80]}). Cached values must be cache-key strings "
                                     f"like 'players' or 'host.0'. "
                                     f"Did you mean type='computed' (selector) or type='preset' (literal)?")
                    else:
                        self._check_cached_ref(pval, pp)
                elif ptype == "computed":
                    if not (isinstance(pval, dict) and "selector" in pval):
                        self.err(pp, f"Param '{pname}' has type='computed' but value is not a selector object "
                                     f"(got {repr(pval)[:80]}). Computed values must be "
                                     f'{{\"selector\": \"...\", \"params\": [...]}}. '
                                     f"Did you mean type='preset' (literal) or type='cached' (cache key)?")
                    elif isinstance(pval, dict) and pval.get("selector") == "getCachedValue":
                        # Warn: type="computed" wrapping getCachedValue is verbose — use type="cached" directly.
                        inner_params = pval.get("params", [])
                        if (len(inner_params) == 1
                                and isinstance(inner_params[0], dict)
                                and inner_params[0].get("name") == "name"
                                and inner_params[0].get("type") == "preset"
                                and isinstance(inner_params[0].get("value"), str)):
                            cached_name = inner_params[0]["value"]
                            self.warn(pp, f"Param '{pname}' uses verbose getCachedValue wrapper — "
                                          f"replace with type='cached', value='{cached_name}'.")

            names.append(p["name"])
        return names

    def _check_selector(self, obj: dict, path: str):
        sel = obj["selector"]
        params = obj.get("params", [])

        if sel not in SELECTORS:
            self.err(path, f"Unknown selector '{sel}'")
            return

        spec = SELECTORS[sel]
        names = self._param_names(params, path)

        # Warn: add/subtract by a preset literal 1 → use inc/dec instead
        if sel in ("add", "subtract"):
            preset_vals = [p.get("value") for p in params if isinstance(p, dict) and p.get("type") == "preset"]
            if 1 in preset_vals:
                replacement = "inc" if sel == "add" else "dec"
                self.warn(path, f"'{sel}' with a preset value of 1 — use '{replacement}(arg)' instead.")

        # Error: equals/notEqual with a boolean preset argument. Ludio's
        # equals/notEqual only compare numbers and strings — comparing a
        # boolean cache var against true/false is a no-op at runtime. Use
        # getCachedValue (or wrap with logicalNOT for "is false") directly.
        if sel in ("equals", "notEqual"):
            for p in params:
                if isinstance(p, dict) and p.get("type") == "preset" and isinstance(p.get("value"), bool):
                    self.err(path, f"Selector '{sel}' has a boolean preset argument "
                                   f"(value={p['value']}). equals/notEqual only work on numbers "
                                   f"and strings. To check if a cached boolean is true, use it "
                                   f"directly via getCachedValue (or via type='cached'); to "
                                   f"check if it is false, wrap with logicalNOT.")
                    break

        if spec.get("variadic"):
            return  # Any names are fine

        if spec.get("zero"):
            if names:
                self.err(path, f"Selector '{sel}' takes no params but got: {names}")
            return

        required = spec.get("params", [])
        optional = spec.get("optional", [])
        variadic_extra = spec.get("variadic_extra", False)
        zero_or_optional = spec.get("zero_or_optional", False)

        # Check all required params present
        for req in required:
            if req not in names:
                self.err(path, f"Selector '{sel}' missing required param '{req}' (got: {names})")

        # Check no unexpected params (unless variadic_extra allows extras after required)
        if not variadic_extra and not zero_or_optional:
            allowed = set(required) | set(optional)
            for n in names:
                if n not in allowed:
                    self.err(path, f"Selector '{sel}' has unexpected param '{n}' (allowed: {sorted(allowed)})")
        elif variadic_extra:
            # Only the required ones are enforced; extras are fine
            pass

    def _payload_fields(self, payload: Any) -> set:
        fields = set()
        if isinstance(payload, dict):
            for section in ("preset", "cached", "computed"):
                if section in payload and isinstance(payload[section], dict):
                    fields.update(payload[section].keys())
        return fields

    def _check_action(self, obj: dict, path: str):
        key = obj["key"]
        payload = obj.get("payload", {})

        # Canonical field ordering on the action itself and on its payload.
        self._check_field_order(obj, ACTION_FIELD_ORDER, path, "action")
        if isinstance(payload, dict):
            self._check_field_order(payload, PAYLOAD_SECTION_ORDER, f"{path}.payload", "payload")

        if key not in ACTIONS:
            self.err(path, f"Unknown action key '{key}'")
            return

        spec = ACTIONS[key]
        fields = self._payload_fields(payload)

        # hidePlayersHands.userIds expects a LIST of player IDs. Common bug: pass
        # a single-player cache var (e.g. "robber_crook_player") which resolves to
        # a string scalar. The action silently no-ops in that case.
        if key == "hidePlayersHands" and isinstance(payload, dict):
            preset_s = payload.get("preset") if isinstance(payload.get("preset"), dict) else {}
            cached_s = payload.get("cached") if isinstance(payload.get("cached"), dict) else {}
            computed_s = payload.get("computed") if isinstance(payload.get("computed"), dict) else {}

            if preset_s and "userIds" in preset_s and not isinstance(preset_s["userIds"], list):
                self.err(path, "hidePlayersHands.preset.userIds must be a list of player IDs.")

            if cached_s and isinstance(cached_s.get("userIds"), str):
                src = cached_s["userIds"].split(".")[0]
                shape = self.cache_types.get(src)
                if shape == "scalar":
                    self.err(path,
                             f"hidePlayersHands.cached.userIds = '{cached_s['userIds']}' "
                             f"points to a SCALAR cache value, but userIds must be a LIST "
                             f"of player IDs. Wrap with createList in 'computed', or use a "
                             f"plural cache variable (e.g. 'activeRobbers', 'players').")

            if computed_s and isinstance(computed_s.get("userIds"), dict):
                cv = computed_s["userIds"]
                csel = cv.get("selector")
                if csel and csel not in _LIST_RETURNING_SELECTORS and csel not in ("ifElse", "getCachedValue"):
                    self.err(path,
                             f"hidePlayersHands.computed.userIds uses selector '{csel}' which "
                             f"returns a scalar. userIds must be a LIST of player IDs.")

        # playCards.playable must be the literal string "availableCards" or
        # "allAvailable" — not a list of card names. To restrict which cards
        # are playable, use playableInclude.cards / playableExclude.cards
        # alongside playable: "availableCards".
        if key == "playCards" and isinstance(payload, dict):
            preset_s = payload.get("preset") if isinstance(payload.get("preset"), dict) else {}
            playable_val = preset_s.get("playable") if preset_s else None
            if playable_val is not None and playable_val not in ("availableCards", "allAvailable"):
                self.err(path,
                         f"playCards 'playable' must be the literal string "
                         f"'availableCards' or 'allAvailable' (got {playable_val!r}). "
                         "To limit which cards can be played, use 'availableCards' plus "
                         "'playableInclude.cards' (whitelist) or 'playableExclude.cards' "
                         "(blacklist) — both are lists of card names. See roundabout.json "
                         "for the canonical pattern.")

        # postHandler must not live inside payload
        if isinstance(payload, dict):
            for section in ("preset", "cached", "computed"):
                if section in payload and isinstance(payload[section], dict):
                    if "postHandler" in payload[section]:
                        self.err(path, f"'postHandler' found inside payload.{section} — it must be a top-level field on the action object")

        # updateScore: secondScore must be a field INSIDE the score dict (alongside
        # list / score / delta), NOT in payload.preset. The action accepts a
        # `scores` array of dicts shaped like
        # {list:[...], score:N, secondScore:true} or {list:[...], delta:N, secondScore:true}.
        # Putting `secondScore: true` in preset silently no-ops — the primary
        # score updates instead of the secondScore. See emeralds.json / topaz_25.json
        # for the canonical pattern (keys: ["list","score","secondScore"]).
        if key == "updateScore" and isinstance(payload, dict):
            preset_s = payload.get("preset") if isinstance(payload.get("preset"), dict) else {}
            if preset_s and "secondScore" in preset_s:
                self.err(path,
                         "updateScore has 'secondScore' in payload.preset — this is silently "
                         "ignored. Move it INTO the score dict alongside 'list' and "
                         "'score'/'delta': add 'secondScore' to the createDict 'keys' array "
                         "and 'true' to the matching 'values' array. See emeralds.json / "
                         "topaz_25.json.")

        # Required fields
        for req in spec.get("required", []):
            if req not in fields:
                self.err(path, f"Action '{key}' missing required payload field '{req}' (present: {sorted(fields)})")

        # Recommended (optional) fields — warn, don't error. e.g. createConversationGroup's
        # 'indicator' (an emoji badge on the group) is optional; the group still works without it.
        for rec in spec.get("recommended", []):
            if rec not in fields:
                self.warn(path, f"Action '{key}' missing recommended payload field '{rec}' (present: {sorted(fields)}). It's optional, but usually set.")

        # Extract payload sections for per-action checks
        preset_s   = payload.get("preset",   {}) if isinstance(payload, dict) else {}
        cached_s   = payload.get("cached",   {}) if isinstance(payload, dict) else {}
        computed_s = payload.get("computed", {}) if isinstance(payload, dict) else {}

        # sounds.list entries must not be bare names — they need a namespace prefix (e.g. soundboard.X, voices.X)
        sounds_list = (preset_s or {}).get("sounds.list")
        if not isinstance(sounds_list, list):
            sounds_list = (computed_s or {}).get("sounds.list")  # may also appear in computed via ifElse
        if isinstance(sounds_list, list):
            for entry in sounds_list:
                if isinstance(entry, str) and entry and "." not in entry:
                    self.err(path, f"sounds.list entry '{entry}' has no namespace prefix — use 'soundboard.{entry}' (or 'voices.{entry}' etc.)")

        # Sound requires sounds.list + playList.X together. sounds.waitForSoundEnd is optional (defaults to false).
        has_sl = "sounds.list" in (preset_s or {}) or "sounds.list" in (computed_s or {})
        has_sw = "sounds.waitForSoundEnd" in (preset_s or {})
        # playList.X may be in cached (static list) or computed (dynamic list)
        has_pl = (any(k.startswith("playList.") for k in (cached_s or {})) or
                  any(k.startswith("playList.") for k in (computed_s or {})))
        if has_sl or has_sw or has_pl:
            if not has_sl:
                self.err(path, "Sound incomplete: 'sounds.list' missing — "
                         "both sounds.list (preset or computed) and playList.X (cached or computed) "
                         "must be present for sound to reach players.")
            if not has_pl:
                self.err(path, "Sound incomplete: no 'playList.X' key in payload.cached or computed — "
                         "both sounds.list and playList.X must be present for sound to reach players.")

        # allUsers must not be used as the 'to' target in createNotification or setLabelInspectors
        if key in ("createNotification", "setLabelInspectors"):
            to_val = (computed_s or {}).get("to")
            if isinstance(to_val, dict) and to_val.get("selector") == "allUsers":
                self.err(path, f"'{key}' uses '{{\"selector\": \"allUsers\"}}' for the 'to' field. "
                         "Spectators receive notifications automatically — use "
                         "cached: {{\"to\": \"players\"}} instead.")

        # createDrawing 'tools': optional whitelist of whiteboard implements. Only a
        # literal list can be checked, so 'cached' (a var name) and 'computed' (a
        # selector) are left alone — a typo'd tool name there surfaces at runtime.
        if key == "createDrawing" and "tools" in (preset_s or {}):
            tools_val = preset_s["tools"]
            if not isinstance(tools_val, list):
                self.err(path, f"createDrawing 'tools' must be a list of tool names, got "
                               f"{type(tools_val).__name__}. Valid tools: {sorted(DRAWING_TOOLS)}.")
            elif not tools_val:
                self.err(path, "createDrawing has an empty 'tools' list — players would get a "
                               "whiteboard with no implements at all. Omit the field entirely to "
                               "keep the default toolset, or list the tools you want: "
                               f"{sorted(DRAWING_TOOLS)}.")
            else:
                for t in tools_val:
                    if not isinstance(t, str):
                        self.err(path, f"createDrawing 'tools' entry {t!r} is not a string. "
                                       f"Valid tools: {sorted(DRAWING_TOOLS)}.")
                    elif t not in DRAWING_TOOLS:
                        # Near-miss hint: casing and the outline/fill suffix are the
                        # two things that actually get mistyped (e.g. 'rectangle',
                        # 'fillRect', 'Circle').
                        near = [v for v in DRAWING_TOOLS if v.lower() == t.lower()]
                        hint = f" Did you mean '{near[0]}'?" if near else ""
                        if t.lower() == "undo":
                            hint = (" 'undo' is not a tool: the whiteboard always shows actors an Undo button "
                                    "(it removes their own last stroke, shape or fill), so drop it from the list.")
                        self.err(path, f"createDrawing 'tools' has unknown tool '{t}'. "
                                       f"Valid tools: {sorted(DRAWING_TOOLS)}.{hint}")
                dupes = sorted({t for t in tools_val if isinstance(t, str)
                                and tools_val.count(t) > 1})
                if dupes:
                    self.warn(path, f"createDrawing 'tools' lists {dupes} more than once — "
                                    "duplicates have no effect.")

        if key == "createKeyboard":
            self._check_create_keyboard(obj, path, preset_s or {}, cached_s or {}, computed_s or {})

        # createVote/createMixVote/createCardVote postHandler checks
        post_handler = obj.get("postHandler")
        if key in ("createVote", "createMixVote", "createCardVote") and post_handler:
            svc = obj.get("saveValueInCache", [])
            if isinstance(svc, list):
                for i, entry in enumerate(svc):
                    if isinstance(entry, dict) and self._refs_vote_result(entry.get("value")):
                        self.err(f"{path}.saveValueInCache[{i}]",
                                 f"'{key}' has postHandler '{post_handler}', so lastActionResult IS the "
                                 "list of winners directly — there is no .voteResult field. "
                                 "Use 'lastActionResult' (not 'lastActionResult.voteResult') when reading results.")
            if post_handler == "randomSelectNeededVoters":
                all_fields = self._payload_fields(payload)
                # The engine drives the random-target count from 'neededVotes' (the
                # vote's needed-votes threshold). Accept 'neededVoters' too, just in case.
                if "neededVotes" not in all_fields and "neededVoters" not in all_fields:
                    self.err(path, f"'{key}' uses postHandler 'randomSelectNeededVoters' but neither "
                             "'neededVotes' nor 'neededVoters' is in the payload. Add 'neededVotes': N "
                             "to specify how many random targets to select.")

        # Live cursors: only on CURSOR_ACTIONS; showCursors a boolean, cursorActors a list
        cursor_fields = [f for f in CURSOR_FIELDS
                         if f in (preset_s or {}) or f in (cached_s or {}) or f in (computed_s or {})]
        if cursor_fields and key not in CURSOR_ACTIONS:
            self.warn(path, f"'{key}' has {cursor_fields}, but live cursors only work on "
                            f"{sorted(CURSOR_ACTIONS)}; the engine ignores them here.")
        elif cursor_fields:
            show = (preset_s or {}).get("showCursors")
            if "showCursors" in (preset_s or {}) and not isinstance(show, bool):
                self.err(path, f"'{key}' 'showCursors' must be true or false (got {show!r}).")
            if "cursorActors" in (preset_s or {}) and not isinstance(preset_s["cursorActors"], list):
                self.err(path, f"'{key}' 'cursorActors' must be a list of player IDs "
                               f"(got {type(preset_s['cursorActors']).__name__}).")
            show_set = any("showCursors" in (s or {}) for s in (preset_s, cached_s, computed_s))
            if "cursorActors" in cursor_fields and (not show_set or show is False):
                self.warn(path, f"'{key}' sets 'cursorActors' but not 'showCursors: true', so no "
                                "cursors are shown and cursorActors does nothing.")
            # cursorColor: hex only; pointless without showCursors; on a teamTurn it
            # should be set, and should match the team's own colour.
            color = (preset_s or {}).get("cursorColor")
            if "cursorColor" in (preset_s or {}) and not (
                    isinstance(color, str) and _CURSOR_COLOR_RE.match(color)):
                self.err(path, f"'{key}' 'cursorColor' must be a hex code, #RGB or #RRGGBB "
                               f"(got {color!r}); colour names are not supported.")
            if "cursorColor" in cursor_fields and (not show_set or show is False):
                self.warn(path, f"'{key}' sets 'cursorColor' but not 'showCursors: true', so no "
                                "cursors are shown and cursorColor does nothing.")
            if key == "teamTurn" and show is True:
                team = (preset_s or {}).get("team")
                teams = ((self.data or {}).get("gameInitOptions") or {}).get("teams") or {}
                teams = list(teams.values()) if isinstance(teams, dict) else teams
                team_color = next((t.get("color") for t in teams if isinstance(t, dict)
                                   and t.get("id") == team), None)
                if "cursorColor" not in cursor_fields:
                    self.warn(path, f"teamTurn '{team}' shows cursors with no 'cursorColor'; add "
                                    f"\"cursorColor\": \"{team_color or '#RRGGBB'}\" to its preset so the "
                                    "clickers' cursors match their team colour.")
                elif (isinstance(color, str) and _CURSOR_COLOR_RE.match(color)
                      and isinstance(team_color, str) and color.lower() != team_color.lower()):
                    self.warn(path, f"teamTurn '{team}' cursorColor {color} differs from the team's "
                                    f"own colour {team_color}.")

        # createEvent: an empty name is a silent no-op in the engine, and the name is
        # player-facing quest text, so it must be a real, readable string.
        if key == "createEvent" and "name" in (preset_s or {}):
            ev_name = preset_s["name"]
            if not isinstance(ev_name, str) or not ev_name.strip():
                self.err(path, f"createEvent 'name' is {ev_name!r}; it must be non-empty text (it is the "
                               "quest/level requirement players see). An empty name records nothing.")
            elif ev_name != ev_name.strip():
                self.warn(path, f"createEvent 'name' {ev_name!r} has leading/trailing spaces; quest "
                                "requirements match the name exactly (case-insensitive), so trim it.")

        # selectCentralWidgetDeck: 'deckBorderColor' must be a colour name or hex code
        if key == "selectCentralWidgetDeck" and "deckBorderColor" in (preset_s or {}):
            border = preset_s["deckBorderColor"]
            if not _looks_like_color(border):
                hint = (f" Did you mean '#{border}'?" if isinstance(border, str)
                        and re.fullmatch(r"[0-9a-fA-F]{6}", border) else "")
                self.err(path, f"selectCentralWidgetDeck 'deckBorderColor' is {border!r}; it takes a colour "
                               f"name ('black') or hex code ('#000000').{hint}")

        # createGenericCardWidget: 'compact' must be one of WIDGET_COMPACT_VALUES
        if key == "createGenericCardWidget" and "compact" in (preset_s or {}):
            compact_val = preset_s["compact"]
            if compact_val not in WIDGET_COMPACT_VALUES:
                near = [v for v in WIDGET_COMPACT_VALUES
                        if isinstance(compact_val, str) and v.replace("_", "") == compact_val.lower().replace("_", "")]
                hint = f" Did you mean '{near[0]}'?" if near else ""
                self.err(path, f"createGenericCardWidget 'compact' is {compact_val!r}, but it only takes "
                               f"{sorted(WIDGET_COMPACT_VALUES)} (omit it for the normal layout).{hint}")

        # createGenericCardWidget: dimensions[0] * dimensions[1] must be >= len(decks)
        if key == "createGenericCardWidget":
            dims_preset   = (preset_s   or {}).get("dimensions")
            dims_computed = (computed_s or {}).get("dimensions")
            decks_preset  = (preset_s   or {}).get("decks")
            decks_computed = (computed_s or {}).get("decks")
            # Only check when decks is a static list — if decks is computed it's assumed to scale correctly
            if isinstance(decks_preset, list) and decks_computed is None:
                if (isinstance(dims_preset, list) and len(dims_preset) == 2
                        and all(isinstance(d, (int, float)) for d in dims_preset)):
                    # Both static: capacity must be >= deck count
                    capacity = int(dims_preset[0]) * int(dims_preset[1])
                    if capacity < len(decks_preset):
                        self.err(path,
                                 f"createGenericCardWidget dimensions {dims_preset} only fit {capacity} deck(s) "
                                 f"but 'decks' has {len(decks_preset)} entries — "
                                 f"increase dimensions so rows × columns >= {len(decks_preset)}.")
                elif dims_computed is not None:
                    # dimensions is dynamic but decks is a fixed-length list — they won't scale together
                    self.err(path,
                             f"createGenericCardWidget 'dimensions' is computed dynamically but 'decks' is a "
                             f"static list of {len(decks_preset)} entries. The grid capacity will vary with "
                             f"player count but the deck list won't — use a computed sublist for 'decks' "
                             f"(e.g. sublist(allDecks, 0, rows * columns)) to match the actual grid size.")

        # One-of constraints
        for group in spec.get("one_of", []):
            if not any(f in fields for f in group):
                self.err(path, f"Action '{key}' requires at least one of {group} in payload")

        # Payload section type consistency
        self._check_payload_types(payload, path)

    def _check_create_keyboard(self, obj: dict, path: str, preset_s: dict, cached_s: dict,
                               computed_s: dict):
        """createKeyboard field checks. Only preset (literal) values can be checked;
        cached and computed ones resolve at runtime."""
        fields = set(preset_s) | set(cached_s) | set(computed_s)

        # Unknown fields: almost always a typo ('clickables', 'backgroundColorMap'),
        # which the engine ignores silently.
        for f in sorted(fields):
            if f in KEYBOARD_FIELDS or f.startswith(KEYBOARD_FIELD_PREFIXES):
                continue
            if f == "maxCount":
                self.warn(path, "createKeyboard has 'maxCount' — that is createInput's length cap. "
                                "The keyboard caps length with 'maxLetters' (and 'minLetters').")
            else:
                self.warn(path, f"createKeyboard has unknown field '{f}'; the engine ignores it. "
                                f"Known fields: {sorted(KEYBOARD_FIELDS)} plus "
                                f"{', '.join(p + '*' for p in KEYBOARD_FIELD_PREFIXES)}.")

        kb_type = preset_s.get("type")
        if "type" in preset_s and kb_type not in KEYBOARD_TYPES:
            self.err(path, f"createKeyboard 'type' must be one of {sorted(KEYBOARD_TYPES)} "
                           f"(got {kb_type!r}).")

        term = preset_s.get("terminationCondition")
        if "terminationCondition" in preset_s and term not in KEYBOARD_TERMINATIONS:
            hint = (" 'get_all_votes' is the vote condition; an input-style action uses "
                    "'get_all_values'." if term == "get_all_votes" else "")
            self.err(path, f"createKeyboard 'terminationCondition' {term!r} is not one of "
                           f"{sorted(KEYBOARD_TERMINATIONS)}.{hint}")

        if "scope" in preset_s and preset_s["scope"] not in ("player", "team"):
            self.err(path, f"createKeyboard 'scope' must be 'player' or 'team' "
                           f"(got {preset_s['scope']!r}).")

        # Key lists: one character per entry. A multi-character entry ('ab', 'Enter')
        # matches no key, so the restriction or colour silently does nothing.
        def check_keys(keys, label):
            if not isinstance(keys, list):
                self.err(path, f"createKeyboard '{label}' must be a list of single characters, "
                               f"got {type(keys).__name__}.")
                return []
            bad = [k for k in keys if not (isinstance(k, str) and len(k) == 1)]
            if bad:
                self.err(path, f"createKeyboard '{label}' entries must be single characters; "
                               f"{bad} match no key.")
            if kb_type == "number":
                letters = [k for k in keys if isinstance(k, str) and len(k) == 1
                           and not k.isdigit() and k != " "]
                if letters:
                    self.warn(path, f"createKeyboard is type 'number' but '{label}' lists "
                                    f"{letters}; the number keyboard has only digits and space.")
            return [k for k in keys if isinstance(k, str)]

        for label in ("clickable", "unclickable"):
            if label in preset_s:
                keys = check_keys(preset_s[label], label)
                if label == "clickable" and isinstance(preset_s[label], list) and not keys:
                    self.warn(path, "createKeyboard 'clickable' is an empty list, so no key "
                                    "can be pressed. Omit it to leave every key clickable.")

        cmap = preset_s.get("backgroundColorMapping")
        if "backgroundColorMapping" in preset_s:
            if not isinstance(cmap, dict):
                self.err(path, "createKeyboard 'backgroundColorMapping' must be a dict of "
                               "{color: [keys]} (a colour name or hex code to a list of "
                               f"single characters), got {type(cmap).__name__}.")
            else:
                seen: Dict[str, str] = {}
                for color, keys in cmap.items():
                    for k in check_keys(keys, f"backgroundColorMapping.{color}"):
                        lk = k.lower()
                        if lk in seen and seen[lk] != color:
                            self.warn(path, f"createKeyboard backgroundColorMapping colours key "
                                            f"'{k}' both {seen[lk]!r} and {color!r}; only one "
                                            "can show.")
                        seen.setdefault(lk, color)

        if "skip" in preset_s:
            skip = preset_s["skip"]
            if not isinstance(skip, str):
                self.err(path, f"createKeyboard 'skip' must be a one-character string such as "
                               f"'👊' or '!' (got {type(skip).__name__} {skip!r}).")
            elif _keyboard_skip_chars(skip) != 1:
                self.err(path, f"createKeyboard 'skip' must be exactly one character (got {skip!r}); "
                               "it becomes a single extra key.")
            elif skip.isalnum() or skip.isspace():
                self.err(path, f"createKeyboard 'skip' is {skip!r}, which a player could also type as "
                               "a letter, digit or space, so the game can't tell a skip from a normal "
                               "answer. Use a symbol or emoji such as '👊' or '!'.")
            else:
                for label in ("clickable", "unclickable"):
                    if isinstance(preset_s.get(label), list) and skip in preset_s[label]:
                        self.warn(path, f"createKeyboard lists the skip key {skip!r} in '{label}'; "
                                        "'skip' already adds that key, so leave it out.")

        lo, hi = preset_s.get("minLetters"), preset_s.get("maxLetters")
        for label, v in (("minLetters", lo), ("maxLetters", hi)):
            if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
                self.err(path, f"createKeyboard '{label}' must be a positive integer (got {v!r}).")
        if isinstance(lo, int) and isinstance(hi, int) and lo > hi:
            self.err(path, f"createKeyboard minLetters {lo} > maxLetters {hi}: Enter can never "
                           "be pressed, so nobody can answer.")

        # viewers see the keyboard read-only; they should not also be actors.
        if "viewers" in preset_s and not isinstance(preset_s["viewers"], list):
            self.err(path, "createKeyboard 'viewers' must be a list of player IDs.")
        if "viewers" in fields:
            def src(f):
                for sec in (preset_s, cached_s, computed_s):
                    if f in sec:
                        return json.dumps(sec[f], sort_keys=True)
                return None
            if src("viewers") is not None and src("viewers") == src("actors"):
                self.warn(path, "createKeyboard 'viewers' is the same list as 'actors'. Viewers "
                                "are the players who watch the keyboard WITHOUT typing — usually "
                                "everyone else, e.g. listsSubtract(players, actors).")
            if preset_s.get("private") is True:
                self.warn(path, "createKeyboard sets both 'private': true and 'viewers'. "
                                "private hides the prompt from non-actors, which defeats the "
                                "point of viewers; drop one of them.")

        # Result shape is createInput's {playerId: answer}, not a vote result.
        svc = obj.get("saveValueInCache", [])
        if isinstance(svc, list):
            for i, entry in enumerate(svc):
                if isinstance(entry, dict) and self._refs_vote_result(entry.get("value")):
                    self.err(f"{path}.saveValueInCache[{i}]",
                             "createKeyboard's lastActionResult is a {playerId: answer} dict, like "
                             "createInput — there is no .voteResult. Read the answers with "
                             "getObjectValues(lastActionResult).")

    def _check_payload_types(self, payload: Any, path: str):
        """Check that values in preset/cached/computed payload sections have appropriate types."""
        if not isinstance(payload, dict):
            return

        preset   = payload.get("preset",   {})
        cached   = payload.get("cached",   {})
        computed = payload.get("computed", {})

        if isinstance(preset, dict):
            for field, value in preset.items():
                if not self._is_preset_value(value):
                    self.err(path, f"payload.preset['{field}'] = {repr(value)[:80]} is not a preset value. "
                                   f"Preset values are strings, numbers, booleans, lists, or dicts — "
                                   f"not selector objects. Did you mean to put this in 'computed'?")

        if isinstance(cached, dict):
            for field, value in cached.items():
                if not isinstance(value, str):
                    self.err(path, f"payload.cached['{field}'] = {repr(value)[:80]} is not a string. "
                                   f"Cached section values must be cache-key strings like 'players' or 'host.0'. "
                                   f"Did you mean to put this in 'computed' (selector) or 'preset' (literal)?")
                else:
                    self._check_cached_ref(value, f"{path}.payload.cached['{field}']")

        if isinstance(computed, dict):
            for field, value in computed.items():
                if not (isinstance(value, dict) and "selector" in value):
                    self.err(path, f"payload.computed['{field}'] = {repr(value)[:80]} is not a selector object. "
                                   f"Computed section values must be selector objects "
                                   f'{{\"selector\": \"...\", \"params\": [...]}}. '
                                   f"Did you mean to put this in 'preset' (literal) or 'cached' (cache key)?")

    def _check_field_order(self, d: Any, canonical: List[str], path: str, label: str):
        """Warn if keys of `d` that appear in `canonical` aren't in canonical order.
        Keys NOT in `canonical` are ignored — only the relative ordering of listed
        keys is enforced. JSON load and Python dict preserve insertion order, so
        d.keys() reflects the on-disk ordering."""
        if not isinstance(d, dict):
            return
        pos = {f: i for i, f in enumerate(canonical)}
        last_idx = -1
        last_key = None
        for k in d.keys():
            if k not in pos:
                continue
            idx = pos[k]
            if idx < last_idx:
                self.warn(path,
                          f"{label} field '{k}' appears after '{last_key}' but the "
                          f"canonical order is {canonical}. Reorder this {label}'s keys.")
                return
            last_idx = idx
            last_key = k

    def _check_action_group(self, obj: dict, path: str):
        allowed = {"name", "repeat", "parallel", "skipCondition", "actions", "checkWinCondition",
                   "turnPlayersToSpectators", "turnSpectatorsToPlayers", "nextGroupNonStop"}
        for k in obj.keys():
            if k not in allowed:
                self.err(path, f"Action group '{obj['name']}' has unexpected field '{k}' (allowed: {sorted(allowed)})")

        self._check_field_order(obj, GROUP_FIELD_ORDER, path, "action group")

        # Validate repeat block structure
        if "repeat" in obj:
            r = obj["repeat"]
            if not isinstance(r, dict):
                self.err(path, "repeat block must be an object")
            else:
                extra = [k for k in r if k != "qnt"]
                if extra:
                    self.err(path, f"repeat block has unexpected fields {extra} — only 'qnt' is allowed. "
                             "'repeatIndex' is provided for free inside the group and must not be declared.")
                if "qnt" in r:
                    q = r["qnt"]
                    if isinstance(q, dict) and "type" in q and "selector" not in q:
                        self.err(path, f"repeat.qnt uses parameter syntax {{\"type\": \"{q.get('type')}\", ...}} "
                                 "which is invalid here — qnt must be a literal integer or a computed selector object "
                                 "{{\"selector\": ..., \"params\": [...]}}")

        # Validate parallel block structure
        # Three parallel types:
        #   smart       — runs N copies of the same group; requires 'qnt'. spaIndex tracks copy index.
        #   independent — runs several different groups in parallel (declared as separate top-level
        #                 groups, each with parallel.type='independent'). Last group in the series
        #                 must carry isLast: true.
        #   dependent   — like independent, but supports cross-group termination via 'conditions'.
        #                 Last group must carry isLast: true.
        if "parallel" in obj:
            p = obj["parallel"]
            if not isinstance(p, dict):
                self.err(path, "parallel block must be an object")
            else:
                ptype = p.get("type")
                if ptype == "smart":
                    allowed_parallel = {"type", "qnt"}
                elif ptype == "independent":
                    allowed_parallel = {"type", "isLast"}
                elif ptype == "dependent":
                    allowed_parallel = {"type", "conditions", "isLast"}
                else:
                    allowed_parallel = {"type", "qnt", "isLast", "conditions"}  # fall back to permissive
                    if ptype is not None:
                        self.err(path, f"parallel.type '{ptype}' is invalid — must be 'smart', 'independent', or 'dependent'.")
                extra = [k for k in p if k not in allowed_parallel]
                if extra:
                    self.err(path, f"parallel block (type={ptype!r}) has unexpected fields {extra} — "
                             f"allowed fields for this type: {sorted(allowed_parallel)}. "
                             "Note: 'spaIndex' is provided for free inside smart parallel groups and must not be declared.")
                if ptype == "smart" and "qnt" not in p:
                    self.err(path, "parallel type='smart' is missing required 'qnt' field — "
                             "smart parallel runs N copies of the same group and needs the count.")
                if "qnt" in p:
                    q = p["qnt"]
                    if isinstance(q, dict) and "type" in q and "selector" not in q:
                        self.err(path, f"parallel.qnt uses parameter syntax {{\"type\": \"{q.get('type')}\", ...}} "
                                 "which is invalid here — qnt must be a literal integer or a computed selector object "
                                 "{{\"selector\": ..., \"params\": [...]}}")

    # Threshold for the repeated-subexpression check. Subtrees smaller than this
    # canonical-JSON length are not worth hoisting (they're usually one-line
    # selectors like `allPlayers()` or `cached:foo` references already).
    REPEATED_SUBEXPR_MIN_SIZE = 80
    # Minimum number of identical occurrences before we warn. 2 is too noisy
    # (every pair of similar args trips it); 3 reliably indicates a real
    # readability problem worth fixing.
    REPEATED_SUBEXPR_MIN_COUNT = 3

    def _check_repeated_subexpressions(self):
        """Warn when the same selector subtree appears ≥3 times inside a single
        action (across both payload and saveValueInCache values). The smell is a
        giant ifElse / formatString / dict whose branches all start with the
        same getCachedObjectValue / getCachedValue / selectElement lookup — that
        block should be hoisted to a `saveValueInCache` temp BEFORE the action
        and referenced via `type='cached'` inside the expression.

        Example: C&R's `robberToDestDecks` action recomputed
        `getCachedObjectValue(posByPlayer, currentPlayer)` 15 times inside a
        single ifElse. That subtree was just `currentPos` (which already
        existed as a cache var); inlining it 15× added ~3KB and obscured the
        actual logic.

        Implementation: canonicalize every selector subtree to sorted-key JSON,
        count occurrences per action, warn on the worst offender per action
        (one warning per action keeps the output focused on the next fix).
        """
        def collect(node, out):
            if isinstance(node, dict):
                if isinstance(node.get("selector"), str):
                    out.append(node)
                for v in node.values():
                    collect(v, out)
            elif isinstance(node, list):
                for v in node:
                    collect(v, out)

        def describe(subtree):
            sel = subtree.get("selector", "?")
            parts = []
            for p in subtree.get("params", []):
                if not isinstance(p, dict):
                    continue
                n = p.get("name", "?")
                t = p.get("type")
                v = p.get("value")
                if t == "preset":
                    vs = repr(v)
                    if len(vs) > 24:
                        vs = vs[:21] + "..."
                    parts.append(f"{n}={vs}")
                elif t == "cached":
                    parts.append(f"{n}=cached:{v}")
                elif t == "computed":
                    inner = v.get("selector", "?") if isinstance(v, dict) else "?"
                    parts.append(f"{n}={inner}(...)")
            return f"{sel}({', '.join(parts)})"

        def walk(node, path=""):
            if isinstance(node, dict):
                if isinstance(node.get("key"), str):
                    subtrees = []
                    payload = node.get("payload")
                    if payload is not None:
                        collect(payload, subtrees)
                    svc = node.get("saveValueInCache")
                    if isinstance(svc, list):
                        for entry in svc:
                            if isinstance(entry, dict) and "value" in entry:
                                val = entry["value"]
                                # A bare getCachedValue AS the entry value is
                                # already the hoisted form — a saveValueInCache
                                # value cannot use the type='cached' shorthand
                                # this check would tell you to switch to, so
                                # counting it only produces advice that breaks
                                # the game. Seeding N vars from one source
                                # legitimately repeats it N times.
                                if (isinstance(val, dict)
                                        and val.get("selector") == "getCachedValue"):
                                    continue
                                collect(val, subtrees)

                    groups: dict = {}
                    for s in subtrees:
                        canon = json.dumps(s, sort_keys=True, separators=(",", ":"))
                        groups.setdefault(canon, []).append(s)

                    worst = None
                    for canon, instances in groups.items():
                        count = len(instances)
                        if count < self.REPEATED_SUBEXPR_MIN_COUNT:
                            continue
                        if len(canon) < self.REPEATED_SUBEXPR_MIN_SIZE:
                            continue
                        weight = count * len(canon)
                        if worst is None or weight > worst[0]:
                            worst = (weight, count, len(canon), instances[0])
                    if worst is not None:
                        _, count, size, sample = worst
                        self.warn(path,
                                  f"action '{node.get('key')}' inlines the same selector subtree "
                                  f"{count}× ({size}-char canonical form): {describe(sample)}. "
                                  "Hoist it to a saveValueInCache temp in an emptyAction BEFORE "
                                  "this action and reference via type='cached' — the action will "
                                  "shrink dramatically and read like the underlying logic. See "
                                  "feedback_cache_repeated_subexpressions.md for the pattern.")
                for k, v in node.items():
                    walk(v, f"{path}.{k}" if path else k)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]")

        walk(self.data, "")

    def _check_videobox_decks_initialized(self):
        """If anything in gameLoop references 'videobox' (as a card movement target
        or deck name), beforeLoopActions must have called createVideoboxDecks. Without
        that init the per-player videobox decks don't exist and playCards/moveCards
        targeting them silently fail at runtime."""
        if not isinstance(self.data, dict):
            return

        before = self.data.get("beforeLoopActions") or []
        loop   = self.data.get("gameLoop") or []

        def has_create_videobox(actions):
            for a in actions:
                if isinstance(a, dict) and a.get("key") == "createVideoboxDecks":
                    return True
                # Search nested action lists too (groups, repeats, parallel)
                for child in (a.get("actions"),) if isinstance(a, dict) else ():
                    if isinstance(child, list) and has_create_videobox(child):
                        return True
            return False

        def mentions_videobox(node):
            if isinstance(node, str):
                return "videobox" in node
            if isinstance(node, dict):
                return any(mentions_videobox(v) for v in node.values())
            if isinstance(node, list):
                return any(mentions_videobox(v) for v in node)
            return False

        if not mentions_videobox(loop):
            return

        if not has_create_videobox(before):
            self.err("beforeLoopActions",
                     "gameLoop references 'videobox' (likely as a playCards target or "
                     "card movement to/from videobox_<player>), but beforeLoopActions "
                     "does not call createVideoboxDecks. Without this initialization "
                     "the per-player videobox decks don't exist and the action will "
                     "silently fail at runtime. Add createVideoboxDecks early in "
                     "beforeLoopActions — copy the pattern from roundabout.json.")


    def _check_skip_condition_shape(self, sc: Any, path: str):
        """skipCondition is either a single selector object or a list of them.
        A common mistake is to pass a raw param dict ({"name": ..., "type": "cached", "value": ...})
        which silently passes most validation but blows up at runtime with
        'invalid selector undefined' because no 'selector' key is present.
        """
        if isinstance(sc, dict):
            entries = [(sc, path)]
        elif isinstance(sc, list):
            entries = [(entry, f"{path}[{i}]") for i, entry in enumerate(sc)]
        else:
            self.err(path, f"skipCondition must be a selector object or list of them (got {type(sc).__name__})")
            return
        for entry, ep in entries:
            if not isinstance(entry, dict):
                self.err(ep, f"skipCondition entry must be a selector object (got {type(entry).__name__})")
                continue
            if "selector" not in entry:
                if "type" in entry and "value" in entry:
                    self.err(ep,
                             f"skipCondition entry is a param dict "
                             f"(type={entry.get('type')!r}, value={entry.get('value')!r}) "
                             "but skipCondition needs a selector object {\"selector\": ..., \"params\": [...]}. "
                             "Wrap the value in a selector like equals(cached_var, true) or logicalNOT(arg). "
                             "Otherwise Ludio errors at runtime with 'invalid selector undefined'.")
                else:
                    self.err(ep, "skipCondition entry is missing the 'selector' key — "
                             "each entry must be a selector object {\"selector\": ..., \"params\": [...]}.")

    def _check_structural(self, obj: dict, path: str):
        # repeat/parallel must not appear directly on an action object (one with a 'key')
        if "key" in obj:
            for bad in ("repeat", "parallel"):
                if bad in obj:
                    self.err(path, f"'{bad}' found on action object with key='{obj['key']}' — repeat/parallel belong on action groups (objects with 'name'+'actions'), not on individual actions")

        # Check that items inside an 'actions' array are not action-group objects
        # (i.e. objects with 'repeat'/'parallel' but no 'key' — those should be top-level groups)
        if "actions" in obj and isinstance(obj["actions"], list):
            for i, item in enumerate(obj["actions"]):
                if isinstance(item, dict) and not item.get("key") and ("repeat" in item or "parallel" in item):
                    self.err(f"{path}.actions[{i}]",
                             "Action group with repeat/parallel found inside an 'actions' array — "
                             "it must be extracted to the top-level gameLoop list")


# ─── Describe-JSON validator ─────────────────────────────────────────────────

def validate_describe(data):
    """Validate a Describe JSON (game_jsons/<game>_describe.json). These files map to
    a setup's TOP-LEVEL fields (name/description/rules/tags/banner), NOT `raw`.
    Conventions enforced here:
      • Every rule-section `name` must be from the fixed rulebook set (the games UI only
        renders these tabs): "Basic Rules" | "Advanced Rules" | "Win Conditions" |
        "Mechanics" | "Day Voting". Anything else (e.g. "Scoring") silently breaks the
        rulebook — fold that content in as a `content[].title` under an allowed section.
      • A "Win Conditions" section is expected (warned if absent).
      • Rule content text may use newline tags (<br>) but NOT bold/italic (<b>/<i>) —
        the rulebook renderer doesn't support them, so they show as literal markup.
      • Every rule-section `icon` must be the hardcoded string "icon.png" (the engine
        resolves it to the setup's own rulebook icon; a Cloudinary URL renders wrong).
      • description.Duration must be a single value, never a range — for round-by-round
        games write "N mins/round" (e.g. "6 mins/round").
      • description.summary should be 1-2 short sentences; it shows on the games grid
        (try.ludio.gg/games), so overly long summaries are flagged.
    """
    ALLOWED_SECTIONS = {"Basic Rules", "Advanced Rules", "Win Conditions", "Mechanics", "Day Voting"}
    errors, warnings = [], []
    section_names = []
    for i, rule in enumerate(data.get('rules', []) or []):
        icon = rule.get('icon') if isinstance(rule, dict) else None
        if icon != 'icon.png':
            errors.append((f"rules[{i}].icon",
                           f'Describe-JSON rule icon must be hardcoded to "icon.png" (got {icon!r}).'))
        name = rule.get('name') if isinstance(rule, dict) else None
        section_names.append(name)
        if name not in ALLOWED_SECTIONS:
            errors.append((f"rules[{i}].name",
                           f'Rule section name {name!r} is not allowed. Use one of '
                           f'{sorted(ALLOWED_SECTIONS)} — put other topics (e.g. scoring) as a '
                           'content[].title inside an allowed section.'))
        # <br> is allowed; <b>/</b>/<i>/</i> are not (rulebook renders them literally).
        for j, item in enumerate(rule.get('content', []) or []):
            text = item.get('text') if isinstance(item, dict) else None
            if isinstance(text, str) and re.search(r'</?[bi]>', text):
                bad = sorted(set(re.findall(r'</?[bi]>', text)))
                errors.append((f"rules[{i}].content[{j}].text",
                               f'Rule text contains unsupported bold/italic tag(s) {bad} — '
                               'the rulebook only renders <br>. Remove the tag(s) (keep the words).'))
    if data.get('rules') and "Win Conditions" not in section_names:
        warnings.append(("rules",
                         'No "Win Conditions" section — games generally include one describing how the '
                         'game is won.'))
    desc = data.get('description')
    # description must be a STRUCTURED OBJECT (maps to the setup's overview card / games grid),
    # never a bare string. A plain string renders wrong and is the classic deploy-clobber bug.
    if desc is not None and not isinstance(desc, dict):
        errors.append(("description",
                       f'description must be an OBJECT (got {type(desc).__name__}: {desc!r:.60}). '
                       'Use keys summary/description_title/players/"# Players"/Duration — see a correct '
                       'example like Grapheme. A bare string breaks the overview card and games grid.'))
    if isinstance(desc, dict):
        REQUIRED = ["summary", "description_title", "players", "Duration"]
        missing = [k for k in REQUIRED if not desc.get(k)]
        if missing:
            errors.append(("description",
                           f'description object is missing required non-empty key(s) {missing}. '
                           'Required: summary, description_title, players, Duration '
                           '(and conventionally "# Players").'))
        dur = desc.get('Duration')
        if isinstance(dur, str) and re.search(r'\d\s*[-–—]\s*\d', dur):
            errors.append(("description.Duration",
                           f'Duration must not be a range (got {dur!r}). Give a single value — for '
                           'round-by-round games use "N mins/round" (e.g. "6 mins/round").'))
        summ = desc.get('summary')
        if isinstance(summ, str) and len(summ) > 200:
            warnings.append(("description.summary",
                             f"summary is {len(summ)} chars — condense to 1-2 short sentences "
                             "(≤ ~200 chars); it shows on the games grid at try.ludio.gg/games."))
    return errors, warnings


def _looks_like_describe(data):
    return (isinstance(data, dict) and 'gameInitOptions' not in data
            and 'gameLoop' not in data and ('rules' in data or 'description' in data))


# ─── Entry point ─────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 validate_game_json.py path/to/game.json")
        sys.exit(1)

    path = sys.argv[1]
    try:
        with open(path) as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"JSON parse error: {e}")
        sys.exit(1)
    except FileNotFoundError:
        print(f"File not found: {path}")
        sys.exit(1)

    if _looks_like_describe(data):
        errors, warnings = validate_describe(data)
    else:
        v = Validator(data)
        v._source_path = os.path.abspath(path)
        errors, warnings = v.run()

    if not errors and not warnings:
        print(f"✓ No errors found in {path}")
        sys.exit(0)

    if errors:
        print(f"✗ {len(errors)} error(s) in {path}\n")
        for loc, msg in sorted(errors):
            print(f"  [{loc}]\n    {msg}\n")

    if warnings:
        print(f"⚠ {len(warnings)} warning(s) in {path}\n")
        for loc, msg in sorted(warnings):
            print(f"  [{loc}]\n    {msg}\n")

    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
