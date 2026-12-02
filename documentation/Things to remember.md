# Things to Remember — Ludio Game Engine

## 1. JSON Structure, Setup & Flow

- **Architecture:** A game JSON has distinct sections: `gameInitOptions`, `visualSettings`, `beforeLoopActions`, `gameLoop`, `winCondition` (or `playersWinCondition`), and `postGameActions`. If players can become spectators (i.e. leave mid-game) or spectators can become players (i.e. join mid-game), there are also sections for `turnPlayerToSpectatorActions` and `turnSpectatorToPlayerActions`.
- **beforeLoopActions Limitations:** This is a simple list of actions, NOT action groups. You CANNOT use `repeat` or `parallel` modifiers here. Do all deck creations (`createCustomDeck`, `createDeck`) and array initializations here so they execute only once. The only exception is when setup requires `repeat`/`parallel` — in that case, put it in the first `gameLoop` group with `skipCondition: gameLoopIndex > 0`.
- **`createGenericCardWidget` Placement:** Never call `createGenericCardWidget` before all decks referenced in its `"decks"` field have been created. Since position decks (created with `repeat`) must live in the first `gameLoop` group, `createGenericCardWidget` must also be in the `gameLoop` (with `skipCondition: gameLoopIndex > 0`), placed after all deck-creation groups.
- **`repeat`/`parallel` Must Be Top-Level on Action Groups:** A `repeat` or `parallel` block modifies an action group — it is a top-level key alongside `"name"`, `"actions"`, and `"skipCondition"`. It CANNOT appear nested inside an `actions` array. If you find yourself placing `{"repeat": {...}, "actions": [...]}` inside a list of actions, extract it into its own top-level action group.
- **Variables vs Parameters — Critical Distinction:** Ludio has two distinct concepts that must never be confused:
  - **Parameters** are inputs to selector functions. They always have three fields: `"name"`, `"type"`, and `"value"`. The `"type"` can be `"preset"`, `"cached"`, or `"computed"`, and this is the ONLY place where `{"type": "cached", "value": "varName"}` is valid syntax.
  - **Variables** are values stored in cache (`saveValueInCache`) or structural fields like `qnt`. They have NO `"type"` field — a variable is either a literal (`5`, `"red"`, `[]`) or a computed selector object. Writing `{"type": "cached", "value": "numPlayers"}` as a variable is always wrong.
  - Correct `repeat.qnt`: `"qnt": 3` or `"qnt": {"selector": "getCachedValue", "params": [{"name": "name", "type": "preset", "value": "numPlayers"}]}`.
- **Free Variables from Engine Context:** Ludio injects certain variables automatically — never save them to cache *(enforced by validator)*:
  - `repeatIndex` — 0-based index inside a `repeat` block. The `repeat` block only ever has `"qnt"` — never add `"indexVar"` or similar.
  - `spaIndex` — 0-based index inside a `parallel` block.
  - `gameLoopIndex` — increments each outer `gameLoop` iteration.
  - `loopIndex` — inside a nested `[]` loop.
  - `waitingSpectator` — the joining spectator's player ID, inside `turnSpectatorToPlayerActions`.
- **`isActionLoop` is Free Inside Loops:** Within any loop, Ludio provides `isActionLoop` as `true` automatically. Never initialize it to `true` — only set it to `false` when you want to exit the loop.
- **Action Group Fields:** Only use: `name`, `repeat`, `parallel`, `skipCondition`, `actions`, `checkWinCondition`, `turnPlayersToSpectators`, `turnSpectatorsToPlayers`, `nextGroupNonStop`. *(enforced by validator)* Note: `nextGroupNonStop` is always true by default — omit it unless you need `false`.
- **`setImagesRow` Placement:** Place `setImagesRow` (the transparent image row that makes space for the card hand) in `beforeLoopActions`, after any pre-game votes or notifications that shouldn't show the hand area yet.
- **Score Initialization:** Player scores default to 0 at game start. Never call `updateScore` to initialize scores to 0.
- **`turnPlayersToSpectators` / `turnSpectatorsToPlayers` Flags:** Place these on a dedicated empty action group at the end of the `gameLoop` (e.g. `{"name": "Change players", "turnPlayersToSpectators": true, "turnSpectatorsToPlayers": true, "actions": []}`). This marks the safe point for player↔spectator transitions.
- **Individual Actions Can Have `skipCondition`:** Not just action groups — individual action objects inside an `actions` array can also carry a `skipCondition`. Useful for skipping one notification within a group based on a result computed earlier in that same group.
- **`inc`/`dec` for ±1:** Use `inc(arg)` and `dec(arg)` (single param `"arg"`) instead of `add(x, 1)` / `subtract(x, 1)`.
- **showScore Placement:** `showScore` should be called in `beforeLoopActions` so the score display is visible from the start.
- **When to use `showScore`/`updateScore` vs. other score displays:** For individual card games, use `showScore` + `updateScore` in player cameras. For team games: if there's a central widget, consider deck labels on the board instead — it co-locates the score with the game state (see Enigma, Pitfall). If no widget (e.g. Wavelength), use `showScore`/`updateScore` on player cameras.
- **Dot Notation for List Access:** When a selector param needs a specific element of a cached list by hardcoded index, use `{"name": "argN", "type": "cached", "value": "listName.0"}` instead of `selectElement`. Only use `selectElement` when the index is dynamic.
- **Never Repeat Actions with skipConditions When a Variable Already Holds the Value:** If a cached variable already holds the value you need, pass it directly via `cached` — do not write N copies of the same action each hardcoding one possible value with a `skipCondition` guard.
- **Cache Repeated Computations:** If a selector expression is used more than once, compute it once in `saveValueInCache` and reference the cached variable everywhere else. Order `saveValueInCache` entries so later entries can reference earlier ones.
- **Boolean "Update" Flag Pattern:** When updating both a "highest rank" and "highest player" in the same `saveValueInCache` block, compute a single boolean flag first (e.g. `isHighestTrump`), then use it as the `condition` in both updates. Never re-compute the condition inline in each `ifElse` — the first update changes the value and the second comparison will be against the wrong value.
- **Idiomatic Double Loops:** Nested loops restart at the top unless `isActionLoop` evaluates to false. Wrap the outer loop in `[]` (provides `loopIndex`). Inside, use an `emptyAction` to set `isActionLoop: false` to break. Use `repeat` for the inner loop.
- **Action loops are a bare `[]`, not a `parallel` block:** a "play many cards in one turn" loop (Fishbowl's "Round N actions") is `gameLoop: [..., [ {name, actions} ], ...]` with an `emptyAction` that recomputes `isActionLoop`. Never add `parallel.type` to it. **The `isActionLoop` write must sit in a group that is never skipped** — if the only group in the loop is skipped outside its phase, `isActionLoop` never resets and the game stalls forever. Keep a trailing unskipped "advance" group (`isActionLoop = AND(phaseOn, timeLeft > 0, …)`) and initialise it to false.
- **One gameLoop pass = one round.** Transition flags (`turnSpectatorsToPlayers` etc.) fire even when their group is SKIPPED, so a `skipCondition` can't restrict joins to round boundaries. If a pass would otherwise be one turn, wrap the turns in an inner `[ … ]` loop so the outer pass is a whole round (Lucky Letters).
- **Split big `saveValueInCache` blocks.** A game that freezes with no red error right after a large block is the first suspect: Lucky Letters hung on one 25-entry `emptyAction` in which two entries were written twice and read their own earlier value. One `emptyAction` per entry fixed it. Splitting is cheap and safe; try it before deeper theories.
- **Hoist a subtree that appears 3+ times in one action** into a preceding `emptyAction` cache var. Giant `ifElse` trees whose branches all start with the same `getCachedObjectValue`/`formatString` lookup are the smell.
- **Grid movement: intersect, don't scan.** Keep each piece's position in a maintained list, bake the neighbour table at build time, and compute legal squares by `intersect`ing the neighbours with the sets you already keep (empty squares, the capturable enemy bucket). One iteration per piece, not one per direction (Dodgeball, Intransitive). Store each piece's destinations in an object in the same pass so the follow-up click is a lookup.

## 2. Payloads & Selectors (Strict Syntax)

- **Payload Types:** Actions take inputs in their payload divided into `preset` (primitives), `cached` (variables), and `computed` (selector functions like `ifElse`, `listLength`, `formatString`, etc.).
- **No "preset" Selector:** There is no selector called `"preset"`.
- **Don't Wrap Already-List Variables in `createList`:** Before using `createList` with a single cached argument, verify the variable is a scalar. If it's already a list, reference it directly via `cached`. To save a literal value to cache, write it directly: `{"name": "myList", "value": [1,2,3]}`. Similarly, static values in a payload belong in `preset`, not `computed` with a fake selector.
- **Strict Param Structure:** Inside a selector, EVERY item in `params` MUST have exactly three keys: `"name"`, `"type"`, and `"value"`. Never use shorthand.
- **Eager Evaluation Trap:** In an `ifElse` selector, Ludio computes BOTH `thenValue` and `elseValue` regardless of the condition — no lazy evaluation. Never use `ifElse` to guard an expression that would be invalid in one branch. Design both branches to be safe unconditionally — use `remainder` or `minValue` to clamp indices rather than relying on a condition to prevent out-of-bounds access.
- **Safe Lookups & Manipulation:**
  - Always use `defaultValue` with `getCachedObjectValue` so the engine doesn't crash if the key doesn't exist.
  - **`equals` compares only STRINGS and INTEGERS — never booleans (or other types).** Comparing booleans throws `equals arguments are not the same types`. To check a single flag, use `getCachedValue` (true) / `logicalNOT` (false). To compare TWO boolean variables `a` and `b` (XNOR), use `ifElse(condition=a, thenValue=b, elseValue=logicalNOT(b))`.
  - NEVER use `equals` to compare two lists — wrap each in `listToString` first.
  - `getCachedValue` takes exactly one param: `{"name": "name", "type": "preset", "value": "<variableName>"}`. The param name is literally `"name"`.
  - Use `negate` (one `"arg"`) to return the negative of a number, instead of `subtract(0, x)`.
  - In `getCachedObjectValue` and `setCachedObjectValue`, `objectName` is almost always `"type": "preset"` — only `"cached"` if the object name itself is a variable.
  - `logicalAND` accepts unlimited arguments (`arg1`, `arg2`, …). Never nest `logicalAND` inside another — flatten into one call with N args.
- **Strings in Computed:** Formatted strings (e.g. `"videobox_($1)"`) MUST go in `computed`, never `cached`.
- **Any Payload Field Can Be Computed:** For binary outcomes, use a single action with `ifElse` on `sounds.list`, `image`, `header`, `text`, etc. rather than two separate conditional actions.
- **Prefer `type: "cached"` Over `getCachedValue` in Params:** Always use `{"name": "...", "type": "cached", "value": "varName"}` — never wrap in `getCachedValue` inside `type: "computed"`. `getCachedValue` is valid only as a top-level `computed` field or in `skipCondition`.
- **Copying a Cached Var Into a New Var Requires `getCachedValue`:** A `saveValueInCache` entry's top-level `value` must be a literal (`preset`) or a selector (`computed`) — it can NOT be a bare `{"type": "cached", "value": "oldVar"}` reference. To seed `newVar` from an existing `oldVar`, compute it: `"value": {"selector": "getCachedValue", "params": [{"name": "name", "type": "preset", "value": "oldVar"}]}`. (This is the exception to the "prefer type:cached in params" rule above — that rule is about selector *params*, not the entry's top-level value. Serializing the copy as the tuple `["cached","oldVar"]` is a silent bug: the var holds the literal strings, not the value.)
- **`equals` and friends compare scalars only.** Two card OBJECTS never compare equal structurally — compare a unique scalar field instead: `equals(getObjectField(a, "name"), getObjectField(b, "name"))`. Same for `substring`/`formatString`, which need strings.
- **`toString` only accepts numbers** ("toString argument is not a finite number"). To turn anything into text use `formatString("($1)", x)`.
- **`lastActionResult.voteResult.0` is a LIST, not a scalar**, even with `answersQuantity: 1`. Most actions tolerate the wrapper, but `listsSubtract` does not. Unwrap with a temp var: `voteResultList = getCachedValue("lastActionResult.voteResult")`, then `voteWinner = selectElement(voteResultList, 0)` — keep the explicit `selectElement` form even though the validator suggests the dot shorthand.
- **`selectCentralWidgetDeck` result = `{userId: deckId, …}`**, one entry per clicker; there is no `.deck`/`.player`. First clicker: `selectElement(getObjectKeys(lastActionResult), 0)`; a known clicker's deck: `getCachedObjectValue(lastActionResult, cached:clicker)`; count: `listLength(getObjectKeys(lastActionResult))`.
  - **A timeout with no click does NOT replace `lastActionResult`** — it still holds the previous action's result (a bare player id after a `createCardVote`), and `getObjectKeys` on it throws. You can't reset `lastActionResult` (engine var), so guard the read: `staleResult = contains(allPlayers(), formatString("($1)", lastActionResult))` → `clickResult = ifElse(staleResult, {}, lastActionResult)` → `clickers = intersect(getObjectKeys(clickResult), <actors>)`.
  - **Every `selectCentralWidgetDeck` needs a `defaultSelect`**, and its result must be made text (`formatString`) and checked against the offered decks before any `equals`: a bot with no default submits `-1`, and `equals(-1, "hs_freeze")` crashes ("equals arguments are not same types").
  - **`deckBorderColor`** (optional) sets the border colour of the selectable decks while the pick is open: a colour name (`"black"`) or hex code (`"#000000"`). Omit it for the default border. Palette uses black on its colour picks. The validator rejects anything that isn't a name or hex code.
- **`getRemainingTimer` timerId depends on the action:** `cached: lastActionId` for `createInput`/`createVote`; the fixed `preset: "select_central_widget_deck"` for `selectCentralWidgetDeck`. Read it in that action's OWN `saveValueInCache` — the timer no longer exists by the next group ("Not found timer with timerId").
- **`getNonEmptyTeamsIds()`** (no params) returns the ids of every team with players. Use it instead of hand-rolled `concat(ifElse(listLength(getPlayersFromTeam(t)) > 0, [t], []), …)`, and recompute it after roster changes.
- **Showing players' names:** cached player lists (`host`, etc.) hold IDs. Wrap in `getPlayerNamesByIds` before `listToString` — `listToString(cached:host)` prints raw IDs. *(validator flags it)*
- **Selector return types:** the Basic and Advanced Selectors docs give each selector a TypeScript signature and are the authority on list vs scalar. `Record<K, V>` means a dict. Polymorphic `=> any` selectors (`ifElse`, `getCachedValue`, `getObjectField`, …) and dict-returning ones (`createDict`, `setCachedObjectFieldValue`, …) are neither. Known doc bug: `toString`'s param is `value`, not `any`. Google Docs are readable as plain HTML at `https://docs.google.com/document/d/<id>/mobilebasic`.
- **Use `players` Not `allUsers` for Audience Fields:** Spectators automatically receive all notifications, so `allUsers` is redundant. Use `players` in `cached` for `to` (notifications), `labelInspectors` (`setLabelInspectors`), and `playList.0` (sounds). *(enforced by validator for `createNotification` and `setLabelInspectors`)*

## 3. Cards & Actions

- **Never Create Player-Count Aliases:** Do not create variables like `players4` padding `players` to a fixed length. Always use `players` directly with a `repeat qnt: numPlayers` block.
- **One Cards JSON Per Game:** All card types for a game live in a single cards JSON. Only split into a separate file for genuinely reusable cross-game cards (e.g. a shared `bids_cards.json`).
- **Deck Labels Go on `createCustomDeck`, Not on `createCard`:** The `label` field on `createCustomDeck` labels the deck. Fields in a `createCard` payload are card attributes. Create labeled decks in the first `gameLoop` group (with `skipCondition: gameLoopIndex > 0`) using `repeat` + `getPlayerNameById`, since player names are unavailable in `beforeLoopActions`.
- **`createDeck` IMPORTS, `createCustomDeck` BUILDS:** `createDeck` pulls a deck in from the deck store, so its `name` must be the imported deck's script name (rename it locally with `customName`). Every deck the game invents for itself — a discard, a trick pile, a staging area, a pass/tax deck — is a `createCustomDeck`, whose fields are `name` + `public` (plus optional `label`, `counter`, `facedown`, `cardback`). Reaching for `createDeck` with `set: "empty"` and a made-up name is the common slip; the validator's "createDeck.name does not match the script.name" error is usually telling you that you wanted `createCustomDeck`. (Some older games ship the wrong one and the engine tolerates it, so copying them propagates the mistake.)
- **Colour cascades: `visualSettings` is the base, a per-action colour overrides it.** `backgroundColor` / `textColor` / `borderColor` set in `visualSettings` apply to every relevant action; an action setting one of them wins for that action. Both levels work — the trap is overriding them **incompletely**. Give a notification a dark `backgroundColor` and no `textColor` and the text stays at the inherited/default near-black: unreadable, with no error anywhere. So override in complete sets or not at all. Prefer setting the palette once in `visualSettings` — the pattern in the refactored games (Squaffle, Knockout, Braggart), none of which sets a colour on a single notification. Emeralds predates this and paints each notification inline, and its welcome notification has `backgroundColor` + `borderColor` but **no** `textColor` — so recolouring only the keys a lifted block already has silently produces exactly this bug.
- **dealDeck Rules & Safety:** `dealDeck` is the ONLY action to move cards to a player's hand. Always specify `qnt`. Always sort by `weight asc`. Always check the deck has cards before dealing; use `minValue` to avoid over-drawing.
- **Other Card Movements:** `moveCards (type: "deck")` — deck-to-deck only. `moveCards (type: "hand")` — hand-to-hand only. `recallCards` — hand to deck. `recallCards.targets` accepts a single player ID or a list — pass all players at once rather than looping one at a time.
- **playCards Rules:** Omit `oneClick: true` if playing more than 1 card. Always include `"playable": "availableCards"` in preset. `postHandler` is always a top-level field on the action object (not inside payload) — use `"playOneRandomCard"`.
- **postHandlers Placement & Usage:** `postHandler` is always top-level on the action object. For `selectCentralWidgetDeck`, omit if the "nothing clicked" case is handled in `saveValueInCache`. Use postHandlers only on timed actions.
- **createGenericCardWidget Must Precede playCards and selectCentralWidgetDeck:** Call `createGenericCardWidget` in a setup group before any `playCards` or `selectCentralWidgetDeck` — even if those come in a bidding phase that precedes the trick loop.
- **Avoid Dealing Cards to Hands When Possible:** If you only need card data (not physical card-holding), use `getDeckCards` + `selectElement` + `getObjectField` to read card fields directly — no `dealDeck` or `setImagesRow` needed. Show the card to a player via a private `createNotification` with `cached: {image: "cardImageVar"}`.
- **`getCardField` vs `getObjectField` (NOT interchangeable):** `getCardField(cardId, field)` works ONLY inside a `playCards` action, on the played card's ID in that action's result (`lastActionResult.cards.0`); called anywhere else it crashes (`Cannot read properties of undefined (reading 'id')`). Everywhere else, read fields off a card OBJECT (from `getDeckCards`, `playerHand`, `fetchHandField`) with `getObjectField(obj, field)`. Crossing them errors (`getObjectField` on a played-card UUID → `argument is not valid`). Rule: **card ID ⇒ `getCardField` (only in `playCards`); card object ⇒ `getObjectField` (anywhere).** Note `fetchHandField(playerId, "cards")` can return undefined → prefer `playerHand(playerId)` for a reliable list of hand card objects.
- **`getObjectFieldList` Takes `list`, Not `obj`:** `getObjectFieldList`'s first param is `list` (a list of card objects) — it maps over the list returning each element's `field`. Contrast the singular `getObjectField` which takes `obj`. Don't "fix" a `getObjectFieldList` that uses `list`.
- **Cards JSON shape:** every card needs `name`, `label` and `image`. `sets` is `{setName: {cardName: count}}` — NEVER a list of names (a list loads zero copies and the deck is silently empty). Names stay short and structural (`easy_001`); the `label` carries the words, and should name everything that tells cards apart ("Blue 9", not "9") because smart bots read labels. No `\n` in labels. *(validator checks cards JSONs)*
- **`createDeck` needs `customName` when the same stored deck is imported twice**, or the local decks collide: `{"name": "<script.name>", "customName": "<local name>", "set": "<set>"}`.
- **`createCustomDeck` needs `public: true` if it is ever clicked** in a `selectCentralWidgetDeck`. Being a `playCards` target doesn't need it. When the deck name comes from a cache variable the validator can't trace it, so set it defensively.
- **`enlargeOnHover: true` goes on the deck (`createCustomDeck`) as well as on the card** — card-level alone did not enlarge Ballpark's cards.
- **`playCards` always carries a `notification`** prompt (usually a computed `formatString`) so the actor knows what to pick. *(validator)*
- **Enforce playability, never the honour system.** Design `playableInclude`/`playableExclude` (follow suit, unbroken suits, illegal letters) up front. **The filters do nothing unless the action also sets `"playable": "availableCards"`** — the default `allAvailable` makes every card playable (Lucky Letters shipped vowels-after-a-spin this way).
- **`preHandler`** (top-level on the action, beside `postHandler`) validates a selection BEFORE the cards leave the hand, so a rejected play is recoverable: `{"error": "<message>", "success": <boolean selector>}`. Only inside it: `inputCards` (the selected card OBJECTS) and `fetchCardsField({cards, field})`. Everything evaluates eagerly, so guard an empty selection explicitly (`listLength(inputCards) > 0`) and pad before `minValue` (`minValue(append(ranks, <worst>))`).
- **Hand visibility — three different actions:** `showHand(from, to)` lets `to` HOVER over `from`'s avatar to inspect their hand (a hidden-info mechanic; it doesn't open anything); `showAllPlayersHands` physically opens every hand strip; `hidePlayersHands(userIds)` closes them. `playCards` opens the actor's hand by itself.
- **Card-game layout:** any game with `dealDeck` needs `changeLayout` `HIGHLIGHT`/`VERTICAL`. With a board of ≤ 3 rows, also `showAllPlayersHands` after the first deal and `setImagesRow` with the named `"transparent"` image (`maxHeight` 140, or 230 with `increaseHandHeight`). With > 3 rows, omit both — open hands would cover the board. Register `transparent`, `banner` and `wallpaper` in `gameInitOptions.images`. *(validator)*
- **The `player` role always uses the standard avatar** `https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp`, and `gameInitOptions.roles` (not `rolesPreset`) must exist, with every role's `team` pointing at a real team.
- **The visible top of a face-up deck is the LAST element of `getDeckCards`** (index N-1), not index 0. Read the top as `selectElement(concat(getDeckCards(d), DUMMIES), maxValue([0, dec(listLength(getDeckCards(d)))]))` — padded and clamped so an empty deck can't crash.
- **Moving the top card:** `moveCards` with `qnt: 1` and no `cardNames` (`cardNames` matches card NAMES like `sapphire_1`, never ids). `reverseOrder: true` puts moved cards UNDER the existing pile.
- **Random draws:** `selectElement(shuffleList(getDeckCards(deck)), 0)`, not index 0 of `getDeckCards`.
- **Never `createCard` during play.** Pre-build every card variant in the deck JSON, keep a hidden pool deck, and MOVE cards. `setCardsPile` groups same-name cards into one counted pile.
- **`createVideoboxDecks` Supports `preset.facedown: true`:** Makes the per-player videobox decks deal face-DOWN (default is face-up). Use it for games that pass a hidden card through videoboxes (Cockroach-Poker-style, e.g. Not My Problem).

## 4. Voting, Targeting UX, & Interactions

- **`lastActionResult` for Vote Actions:** `createVote` and `createMixVote` produce a result dict: `voteResult` (winning answers list), `voices`, `answersCount`, `answersVoters`. **Safe extraction:** `selectElement(append(lastActionResult.voteResult, <fallback>), 0)` — always append a fallback because an empty `voteResult` (nobody voted) would crash on index 0. **With a postHandler:** `lastActionResult` IS the list directly, so use `selectElement(append(lastActionResult, <fallback>), 0)`.
- **createVote Required Fields:** `title`, `type`, `question`, `terminationCondition`, `actors`, `showResultInRealTime` — all six are mandatory. Use `oneClick: true` to avoid a second confirmation click. *(enforced by validator)*
- **Lists for Actors/Targets:** `actors` and `to` must be lists. Use `createList` to wrap a single player ID.
- **Targeting via Decks:** Prefer `selectCentralWidgetDeck` over `createVote` when players can click their target's public discard deck — this avoids the central-widget squish limitation and is better UX when per-player decks are already visible in the widget.
- **`createVote` + Central Widget UI Conflict:** Running `createVote` while the central widget is displayed squishes the UI. The `removeWidget`/`restoreWidget` workaround hides the cards during voting — prefer `selectCentralWidgetDeck` for player-targeting votes that happen while the widget is visible. Expected to be resolved in Ludio soon.
- **Input Parallelism:** `createInput` is natively parallel — `actors: "players"` gives everyone their own input box simultaneously. Do not wrap in a parallel action group.
- **`createInput` `scope` and `private`:** `scope` is `"player"` or `"team"`. Always set `"private": true` to hide from non-actors. `title` must be a preset string — never a computed `formatString`.
- **Avoid Redundant Pre-Round Notifications:** Don't add a `createNotification` before each `selectCentralWidgetDeck`. Players know the flow — repeated pop-ups are noise.
- **PostHandlers:** Use `postHandlers` (`randomSelectForOneAnswerTargetVote`, `playOneRandomCard`) strictly on timed actions to prevent AFK stalling. Never on untimed actions.
- **Conditional Duration for Disconnected Players:** Any timed action with exactly one actor should compute `duration` as `ifElse(contains(allConnectedUsers, <actor>), <normal_secs>, 1)`. Move `duration` from `preset` to `computed`. Copy the pattern from Emeralds.
  - Include bots: test against `allConnectedUsers ∪ allRobotPlayers`, or bots get the 1 s "disconnected" timer. (`review_patterns.bots_awake` rewrites this automatically in generated games.)
  - Only inside the gameLoop. Setup choices (host picks teams, a variant, the first player) are **untimed — no `duration` at all**.
- **postHandlers available:** `createVote` — `randomSelectForOneAnswerTargetVote` (1 pick), `randomSelectNeededVoters` (N picks, needs `neededVotes`). `playCards` — `playOneRandomCard`, `playOneCardByName`, `playMultipleCards`.
- **Blocking specific words in a `createInput`:** set `options.restrictedWords` (cached or computed) to a list of words; the input box refuses them as they are typed, so nothing has to be judged afterwards. Pair it with `lowerCase: true` and keep the list lowercase. Examples: Rolf (the phrase's real word), Betterbox (`guessedWords`, every valid guess so far this word, reset on a new word).
- **`createCardVote`** votes AT players' cameras while the central widget stays visible — use it instead of `removeWidget → createVote → restoreWidget`, and instead of a deck click that maps back to a player. Payload like `createVote` minus `type`/`title`/`showResultInRealTime`: `question`, `terminationCondition`, `duration`, `answersQuantity`, `allowFewerAnswers`, `allowSkipping`, `allowRevoting`, plus `actors` and `targets` (player IDs). Read the result like the createVote it replaces (`lastActionResult.voteResult`, or `lastActionResult` itself with a postHandler). Drop-in conversion from a bracketed `createVote type:target_point`: change the key, drop `type`, add `answersQuantity: 1`, keep everything else, delete the remove/restore pair. Only convert "choose a PLAYER" clicks — leave "click a card" clicks and continue gates alone. `createCardVote` draws its own actor→target arrow, so delete any `drawArrows` that follows it (a converted deck click usually had one). Reference: Spycraft, Spy Noir, Rainbow Blackjack.
- **Hide the widget around `createVote`/`createInput`/`createMixVote` in the gameLoop** (`removeWidget`/`restoreWidget` `GenericCardWidget`) unless the vote is at players (then `createCardVote`) or players type while looking at the board (then `createKeyboard`). Keeping the widget visible during a `createInput` was tried and reverted. The older workaround for "see the board while typing" — a timed `selectCentralWidgetDeck` plus `takeWidgetScreenshot` → `cached.image` on the input (Palette) — predates `createKeyboard`.
- **`createKeyboard`** is a `createInput` drawn as an on-screen keyboard beside the central widget, so the board stays up while players type. Same required fields as `createInput` (`title`, `type`, `question`, `terminationCondition`, `scope`, `actors`) and the same result: `lastActionResult` is `{playerId: answer}`, read with `getObjectValues` (no `.voteResult`). `type` is `text` or `number` (digits + space only). Extras:
  - `minLetters` / `maxLetters` — Enter is disabled below the minimum, typing stops at the maximum (spaces don't count). `maxLetters: 1` = a single-letter guess. Not `maxCount`, which is createInput's.
  - `clickable` / `unclickable` — lists of single lowercase characters. Only clickable keys can be pressed (on screen or the physical keyboard); unclickable keys are semi-transparent; `unclickable` wins when a key is in both.
  - `backgroundColorMapping` — `{color: [keys]}`, colour names or hex; key text is always white. This is how Wordle/Hangman feedback is shown (green = already found, etc.). Usually `computed` via `createDict(keys: ["#6aaa64"], values: createList(cached guessLetters))`.
  - `viewers` — players who see the same keyboard read-only (they can't type). Usually everyone else: `listsSubtract(allPlayers, actors)`. Don't combine with `private: true`.
  - `skip` — one non-alphanumeric character (`"👊"`, `"!"`), drawn as an extra white key at the right end of the top row, next to P. Pressing it submits that character as an ordinary string answer, so one keyboard can offer "guess a letter" or a second choice that can't be mistaken for a letter (Knockout: `👊` = attempt a Knockout, then a `createCardVote` picks the target). Read it with `contains(getObjectValues(lastActionResult), "👊")`, and keep it out of any fallback that treats the answer as a letter. To offer it only sometimes, use two keyboards with opposite skipConditions rather than a computed `skip`. The validator rejects letters, digits, spaces and multi-character values.
  - All of createInput's validation fields work (`checkIfValid`, `checkIfInvalid`, `checkIfSingle`, `overrideSpellCheck`, `options.startLetters`/`restrictedWords`/`restrictedLengths`, `allowResubmit`, `suppressHistory`, `showResult`, `revealResults`, `aiBotContext.*`). Terminations: `get_all_values`, `get_majority`, `get_two_thirds`, `time`. With `time`, text typed but not submitted with Enter is lost.
  - Reference setups on staging: "Keyboard Demo" `c9fbaa8a` (one step per field), "Is it a Word? Keyboard" `a0765213`, "Knockout Keyboard" `dafcc2b7` (turn-based letter guess with the board visible).
- **Live cursors: `showCursors` / `cursorActors`**, on `teamTurn` (Pitfall) and `createPuzzgrid` (Nexus) only. `showCursors: true` shows everyone the `cursorActors`' mouse cursors moving around the screen in real time. `cursorActors` is a list of player IDs (Pitfall: the guessing team, `getPlayersByRole("red_player")`); omitted, it is probably every player (unconfirmed). Nexus uses `showCursors` alone. The validator warns on other actions and on `cursorActors` without `showCursors: true`.
  - **`cursorColor`** (2026-12-02) goes in the same `preset` as `showCursors` and tints those cursors. It must be a hex code (`#RGB` or `#RRGGBB`); colour names are not accepted. **On a `teamTurn`, always set it to that team's own colour** from `gameInitOptions.teams` (Pitfall: red `#D83232`, blue `#4EC1D0`), so the clickers' cursors match their team. Example: `"preset": {"team": "red", "showCursors": true, "cursorColor": "#D83232"}`. Live on prod Pitfall, Pitfall League, Speedfall and the Pitfall DEMO. The validator errors on a non-hex value and warns when a cursor-showing `teamTurn` has no `cursorColor`, when the colour doesn't match the team, or when `cursorColor` is set without `showCursors: true`.
- **Cards vs votes:** 2–5 options → a vote is fine. Many options (10 positions on a spectrum) → one deck per option + `selectCentralWidgetDeck`, mapped back through a lookup dict. Choices go as **hand cards** when the board is crowded, as **clickable piles** when it has room — never a `createVote` that switches the view away from the board.
- **Multi-actor `selectCentralWidgetDeck` ends only when ALL actors click.** For "first click decides", use `terminationCondition: get_needed_votes, neededVotes: 1`.
- **Engine bug, not ours:** with back-to-back `neededVotes: 1` deck clicks, a fast double-click can land the second click in the next action even on a deck outside its `decks`. Don't add defensive guards to game JSONs for it.
- **Bots must not take game-ending clicks meant for humans:** intersect the actors with `allHumanPlayers()`, or skip the ACTION — never a parallel group.
- **`parallel` blocks:**
  - `{"type": "independent"}` — children run concurrently, each to its own `terminationCondition`.
  - `{"type": "dependent", "conditions": {<otherStage>: {<voteTarget>: "stopAllVotes"}}}` — ends early when a sibling stage's poll picks that target. `stopAllVotes` is the only termination action. Use it when a role can interrupt a phase (Royal Mafia's Prince/Arsonist).
  - **No stage-level `skipCondition` on a parallel stage** — put one on every action inside it, reading a skip flag pre-computed OUTSIDE the block. Give each role its own flag (`policeSkip`, `vigilanteSkip`), and make vote-target strings unique across concurrent dependent blocks.
  - **Inside `parallel: {type: smart}`, don't derive per-iteration values with selectors over `spaIndex`** — every iteration ends up with the same value. Pre-compute a dict keyed by player in a sequential stage before the block, then look up by `actor = activeList[spaIndex]` (Dodgeball's `playerToPossibleMoves`).
  - **No shared scratch vars in a parallel `saveValueInCache`** — iterations race on them. Inline the computation into `setCachedObjectFieldValue`'s `value` instead of saving it to a temp first.

## 5. Standard Game Patterns

- **No in-game tutorial (Ankit, 2026-11-26).** Games do NOT ask who needs the tutorial and have no tutorial groups. The rules live in the game's **Quick Rules** carousel (`setup.quickRules`), which anyone can open during the call, so every new game ships a Quick Rules carousel instead (`scripts/quick_rules/GUIDE.md`). All prod games were stripped on 2026-11-26 with `scripts/remove_tutorials/remove_tutorials.py` (it removes the vote, every tutorial-only group/action, and folds `tutorial`/`learners` reads to false/[]). The validator now errors on a tutorial vote or a tutorial-gated group.
- **Welcome Notification Pattern:** The first `createNotification` in `beforeLoopActions` (after the host is found) must use `computed.text` with `formatString` referencing the host name — never hardcode `"text"`. Duration is always 8. Template:
  ```json
  {
    "key": "createNotification",
    "payload": {
      "preset": {
        "header": "Welcome to [Game Name]!",
        "image": "banner",
        "duration": 8,
        "backgroundColor": "<game bg color>",
        "borderColor": "<game border color>",
        "textColor": "white"
      },
      "cached": {"to": "players"},
      "computed": {
        "text": {
          "selector": "formatString",
          "params": [
            {"name": "format", "type": "preset", "value": "<b>($1)</b> is hosting. New to this game? Open <b>Quick Rules</b> any time to see how to play."},
            {"name": "arg1", "type": "computed", "value": {
              "selector": "listToString",
              "params": [{"name": "list", "type": "computed", "value": {
                "selector": "getPlayerNamesByIds",
                "params": [{"name": "ids", "type": "cached", "value": "host"}]
              }}]
            }}
          ]
        }
      }
    }
  }
  ```
- **End of Round & Play Again:** **Always copy the end-of-round host vote verbatim from `emeralds.json`** — only change `backgroundColor`, `textColor`, and `borderColor`. *(validator checks the play-again vote structure and targets)*
  - Trigger the vote every N rounds via `gameLoopIndex % X == Y`. Save result to `playAgain`; tie `gameOverCondition` to `logicalNOT -> playAgain`.
  - Insert an untimed "Review Round" `selectCentralWidgetDeck` before the vote so players can see the field.
  - End the loop with an empty group containing `"checkWinCondition": true`. No need to manually skip actions if `playAgain` is false — the engine terminates naturally.
- **Win Conditions & Winner Announcements:**
  - Team-based → `winCondition` (dict mapping team names to boolean selectors). Individual → `playersWinCondition`.
  - **Always copy the `postGameActions` notification verbatim from Emeralds** (only change `backgroundColor` and `borderColor`). It uses the `winner` cache variable with `ifElse` to produce `"($1) wins!"` vs `"($1) share the win!"`. *(validator checks this structure)*
- **`winnersInfo` (optional top-level section):** Records the *structured* game result alongside — not instead of — `winCondition`/`playersWinCondition`. Those resolve the winner to a display **string**, which is fragile: it breaks when a player renames themselves mid-call and carries no stable identity. `winnersInfo.userIds` instead saves the actual **player IDs** of the winning team (e.g. `getPlayersFromTeam(teamId ← the cached winning team)`), which is what downstream Ludio features should key off. Prefer adding it to new games. *(validator checks the field set and shapes)*
  - Note the deliberate inversion: `playersWinCondition.winners` **must** wrap in `getPlayerNamesByIds` because it is rendered as text; `winnersInfo.userIds` must **not** — names defeat the block's entire purpose.
- **`createEvent` (quests & levels, 2026-12-02):** records that players did something, for the admin panel's Quests and Levels. Payload: `name` (string, preset) and `players` (one player ID or a list, usually a `computed` selector). `name` is the **exact text players see** in their quest/level requirements, so write it as a readable task ("Be a Guide in Pitfall"); the admin Quest/Level must use the same name (case-insensitive; names already recorded appear as suggestions). Each call saves one row per player with the date; **bots and DEMO setups are skipped**, and an event **only counts if the game finishes normally**. An empty `name` or no real players is a silent no-op, so the game never breaks but nothing is credited. Place it right where the thing happens. Pitfall family: two calls (`getPlayersByRole` `red_codemaster`, then `blue_codemaster`) right after the `showRole` that follows the Guides' `setRole`. In Pitfall, Speedfall and the DEMO that is the "Setting up" group; in Pitfall League it is "Choose Guides". Live on all four prod Pitfall setups. *(validator: `name` + `players` required; empty or space-padded name flagged)*
  - `highScore`/`lowScore` are optional score telemetry (e.g. tracking a game's best score over time) and each must be a single number, not a list. Only include them where scores are comparable **across sessions** — Rainbow Blackjack yes; most card games no, since players play a variable number of rounds, so the raw number says nothing. Exception (Ankit, 2026-11-24): a host-picked game length (Yo Ho Ho's Short/Medium/Full) is fine. The record is understood to come from the longest mode, so don't split by mode or add a mode field.
  - Fields are bare selector objects — there is no `payload`/`preset`/`cached`/`computed` wrapper, unlike actions. Full field set: `userIds`, `highScore`, `lowScore`.
- **2-Team Guessing Games — Standard Setup Pattern:** (Enigma, Pitfall, Wavelength, etc.) All run in `beforeLoopActions`:
  1. Host picks cluegivers via `createVote` (type `target_point`, `allowFewerAnswers: true`, `answersQuantity: numPlayers-2`, `targets: players`).
  2. Pad to safe minimum if <2 are picked (1 selected → `append` one more; 0 → `sublist` 2 from pool).
  3. Split cluegivers: `shuffleList` → `integerDivide(numCluegivers, 2)` → `sublist` to Red / Blue.
  4. Split non-cluegivers: `listsSubtract(players, safeCluegivers)` → `shuffleList` → `integerDivide` → `sublist` to Red / Blue.
  5. Four `setRole` calls — redCluegiver, blueCluegiver, redPlayer, bluePlayer (each accepts a list).
  6. Derive team lists with `getPlayersFromTeam`. Initialize cluegiver pointers to the **last** element so `nextPlayer` returns the **first** on round 1.
  7. `removeAllHighlights` → `highlightPlayers` Red (#D83232) → Blue (#4EC1D0) → `changeLayout` (HIGHLIGHT, VERTICAL, Red=top, Blue=bottom).
  - **Always Red and Blue** for two-team games (Red left/top, Blue right/bottom) — builds familiarity across the library.
  - **Cluegiver rotation:** Advance only the active team's pointer each round via `nextPlayer`. Both `ifElse` branches evaluate (eager evaluation), but only one pointer is written — safe since `nextPlayer` has no side effects.
- **Role-Based Team Formation with Fixed Clickers (Enigma variant):** After the main team split, two additional `createVote` actions (type `target_point`, `answersQuantity: 1`) let the host pick one fixed clicker per team. Enigma-specific; most 2-team games don't need this.
- **Round Winner Feedback (Fast-Paced Games):** Prefer sound effects + `animateBox` over `createNotification`/`highlightPlayers` for round-winner feedback. Use `emptyAction` with `sounds.list`/`playList.0` for broadcast sound, then `animateBox` on scoring winners' camera boxes. Reserve `createNotification` for slower games where the extra clarity is worth the time.
- **Spectator Management:** In `turnSpectatorToPlayerActions` and `turnPlayerToSpectatorActions`, recompute `players` and `numPlayers` using `allPlayers` (not arithmetic). Grant late joiners `currentMinScore` to avoid starting at 0. Place `"turnSpectatorsToPlayers": true` / `"turnPlayersToSpectators": true` on a dedicated empty "Change players" group at end of `gameLoop`. Always end both transition sections with `changeLayout`.
  - **Compute `currentMinScore` at round-end, not in the transition:** `getMinCurrentScore` counts the just-joined spectator's default 0, so calling it inside `turnSpectatorToPlayerActions` returns 0. Cache `currentMinScore = getMinCurrentScore()` at round-end (before the transition) and reference the cached value (pattern: Emeralds).
  - **Over-deal smell:** a spectator who joins mid-game missed the first-round deal, so the transition deals them a starting hand. This is safe with **bulk-recall-then-fixed-deal** refill (`recallCards` the whole deck, then `dealDeck` a fixed N — self-correcting). It DOUBLE-DEALS with **deficit/top-up refill** (`deal(target − currentHandCount)`) because the transition's explicit deal is redundant with it; fix by dropping the transition's explicit deal and letting the deficit refill handle it.
- **Play-again vote details:**
  - "Reset scores" has no action: compute per-player `updateScore` deltas of `-currentScore`.
  - **Sticky reset bug:** any game whose play-again vote is skipped in some rounds MUST set `reset = false` inside the "Reset scores" group, or one "Reset" vote wipes the scores at the end of every later round (symptom: everyone at 0 except whoever just scored).
  - **Interference is the one deliberate exception** to the Emeralds labels: "Reset scores, shuffle teams" / "Keep scores, keep teams" / "I'M SO DONE", because keeping scores also keeps teams. The validator exempts it by filename. Copy it only for a game with the same semantics.
- **Host-ended games have no score threshold.** When the host decides when to stop (the "I'M SO DONE" option), the winner is simply the highest score (`getPlayersWithMaxScore`); drop the original game's "first to N" target.
- **Spectator → player checklist.** Before writing `turnSpectatorToPlayerActions`, answer each: scores (starting value + refresh), cards in hand, one-off cards dealt at setup, role and team (prefer the smaller team; the engine injects the joiner as `waitingSpectator`), every cached player/team list (recompute AFTER `setRole`), highlights and layout, and any other per-player state. Decide during design whether the roster can change at all: round-based party games yes; fixed-roster social deduction (Coup-style) and strict-seat games (Hearts, Euchre) no.
  - **Games that reshuffle teams every round:** put `turnSpectatorsToPlayers: true` on the reshuffle group itself — the first group that reads team membership. On a later group, the joiner is read as a default-role player during the reshuffle and their `setRole` silently skips (Interference).
- **Strings variants:** `gameInitOptions.strings` is `{variantName: {varName: value}}`. The host picks a variant at game start and every var is written to cache, so actions read them via `cached` (`createCodenames cached.words: "words"`). Per-variant images: put both alias sets in `gameInitOptions.images` and an image-alias var in each variant (`bannerImg: "banner"` / `"banner_li"`), then use `cached.image: "bannerImg"`. A strings key put in `preset` is NOT caught by the validator and errors at runtime. Reference: Pitfall. Recipe: `recipes/variant-refactor.md`.
- **Summary cards:** per-entity public info (donations per candidate, suits per player) → one custom deck per entity holding a text card, kept in a cached `summaryDecks` list and re-rendered from `summaryString` when the data changes (Super Dark, Roundabout). `cardText` has no line breaks — comma-join ("Ann 🔴 5, Bo 🔵 3"), and move the old card to a trash deck before creating its replacement.
- **Mafia variants (Royal, Hungarian):** score = money only. Night-kill money splits among all survivors; a day execution's money goes only to the players who voted for it. Win conditions are flags (`townWins`, `mafiaWins`, …) updated as events happen; the win block only reads them. Dictator buyout each day: a number input, the highest bidder pays and gets +0.5 vote. Role night actions sit inline in the shared night stages, gated by per-role `<role>Skip` flags computed before the night.
- **`orderByTeam` vs `changeLayout`:** Use `changeLayout` (HIGHLIGHT, VERTICAL) for explicit left/right team control. Use `orderByTeam` only in standard grid view (not vertical layout) to group teammates next to each other.

## 6. UI, Visuals & Audio Quirks

- **`<b>` Bold Only Works in `createNotification` text:** Bold/italic tags (`<b>…</b>`, `<i>…</i>`) render as bold ONLY in the `text` field of a `createNotification`. They do NOT render in `createVote`/`createMixVote` questions & titles, `createInput` prompts, `createDrawing` questions, `selectCentralWidgetDeck` questions, or the rulebook (`*_describe.json` rule `content[].text`) — those show the raw tags as literal characters (the describe validator hard-errors on them). Keep the words, drop the tags everywhere except notification text.
- **Newlines in createNotification text:** Use `<br/>` for line breaks. `\n` does nothing.
- **Image Aliases Are Presets:** Aliases like `"banner"`, `"winner"`, `"wallpaper"` defined in `gameInitOptions.images` are string literals. Always reference in `preset`, never `cached`.
- **Default Player Role Avatar:** `https://res.cloudinary.com/liars-club/image/upload/card_player_ed7jck.webp` — use unless the spec provides a different one.
- **No Emojis in createCard Text:** `createCard` doesn't support emojis. Use plain text.
- **`ratio` Field on Cards and Widget:** `createCard.ratio` is a **float** (e.g. `1.6`); `createGenericCardWidget.ratio` is a **string** (e.g. `"1.6"`). In practice, `ratio` tends to distort layout — omit unless explicitly required.
- **`compact` on `createGenericCardWidget`:** optional, `"all"` or `"mobile_only"` (omit for the normal layout). On that platform the decks butt together with no margin/padding and get square corners, and deck labels, counters and the eyeball icon only appear on hover (web) or long-press (mobile/tablet). Good for tile boards (Lucky Letters uses `"all"`); avoid it when players must read labels or counters at a glance. The validator rejects any other value.
- **Summary-Card Column Pattern:** For text summaries alongside clickable position decks, add a non-clickable "summary" deck per team as the first column (e.g. `red_clues`, `blue_clues`). Update `createGenericCardWidget` dimensions and prepend summary deck names. Use `counter: false` on summary decks. Do NOT include them in `selectCentralWidgetDeck`.
- **UI Grids:** `dimensions` is `[rows, columns]`. For trick-taking: `[2, numPlayers]`. The easy mistake is reversing to `[numPlayers, 2]`. Set `facedown: true` and label with the player name.
- **setImagesRow and Card Hand Space:** Use with a transparent image only when players hold a hand that opens from the bottom. Heights: `maxHeight: 140` normal; `maxHeight: 230` with `"increaseHandHeight": true`. Use `10` (not `0`) to visually clear the hand area at end of game.
- **Hand Visuals:** For very few cards, set `"increaseHandHeight": true` in `visualSettings` and `"maxHeight": 230` in the `setImagesRow` action.
- **Audio Arrays:** Every action playing a sound needs both: `sounds.list` (soundboard aliases array, in `preset` or `computed`) and `playList.X` (player ID list, in `cached` — e.g. `"playList.0": "players"`). `sounds.waitForSoundEnd` is optional — when omitted it defaults to `false`, meaning the action continues without waiting for the sound to finish. *(sounds.list + playList.X pairing enforced by validator)*
- **`sounds.list` entries must use the `soundboard.` prefix** — e.g. `["soundboard.success"]`, not `["success"]`. *(enforced by validator)*
- **drawArrows:** `computed` payload is a dict where keys are origin player IDs and values are lists of target player IDs.
- **gameInitOptions Timing Fields:** Use exactly one of `time`, `timePerPlayer`, or `timePerRound` (integers, in minutes). *(enforced by validator)*
- **Always Use Spec Assets:** Use wallpaper, banner, and animation URLs verbatim from the spec in `gameInitOptions.images` and `gameInitOptions.animations`.
- **No HTML and no `\n` in vote/input text.** `\n` renders literally everywhere; `<br/>` works only in `createNotification` text. Vote, mixVote and input questions and titles are single-line — separate with ` — ` or ` · `. *(validator warns on tags in question fields)*
- **Whose-turn border is the CSS name `"red"`** (as in Emeralds and Piranha), in every game. `#D83232` is the red TEAM colour and stays for team highlights only. Other markers: blue = passed or out, green = out of cards, gold deck outline = the pile of the player on turn. One meaning per colour; clear each when its state ends.
- **Two-team default colours:** red `#D83232` / blue `#4EC1D0` (Fishbowl), Red left/top, Blue right/bottom. Any team colour must be dark enough for white text.
- **`showScore`:** call once per mapping — it stays live. A second call only for the second score or a changed from/to mapping. Set `order: "highest"` when higher is better. Primary score has no label; the second score is symbol-only (`"($1)🃏"` cards in hand, `"$($1)"` money). It must show something live that isn't already on screen. Hidden scores (money in High Society): `showScore secondScore` from [p] to [p] once per player, then players→players at the end.
- **`updateScore` with `secondScore`:** the flag goes INSIDE the score dict (`keys: ["list", "score", "secondScore"]`), never in `payload.preset` — there it silently updates the primary score. (`showScore` is the action where `preset.secondScore` is correct.) *(validator)*
- **Widget `textColor` colours BOTH the deck labels and the `selectCentralWidgetDeck` prompt**, which sits in a light grey box; a `textColor` on the action itself does nothing. So boards with a widget prompt need black text on a LIGHT board: tint the board art with Cloudinary `e_colorize:90,co_rgb:<light hex>` (its own URL component).
- **`playList.0` plays EVERY sound in `sounds.list`; `playList.1` plays only the FIRST.** Reminder + music needs `.0`. Sounds tied to a player's action play to everyone; only "your turn" reminders are actor-only. A one-item `sounds.list` with `playList.1` is fine.
- **Sound + animation (the standard):** the sound goes on its own `emptyAction` just BEFORE the `animateBox`, with `waitForSoundEnd: false`; the hold goes INSIDE the animateBox as `preset.delay` = the sound's length rounded to 1, 2 or 3 s (never more; with several possible sounds, the longest). Never a separate delay action after it, never the sound on the animateBox itself (it starts late). Per-trick/per-turn animations get no delay. `review_patterns.sound_gaps` implements this.
- **"Sound payload invalid" is a client toast:** the client plays one sound at a time, and a second sound arriving before the first's `play()` resolves aborts it. Fix: wherever another sound can follow within milliseconds for the same player with nothing blocking in between, add a gap of the first sound's length (the sound+animation pattern above does this). Unpaired sounds can use `waitForSoundEnd: true`. A browser autoplay block shows the same toast and can't be fixed from JSON.
- **Guard `animateBox` on a possibly-empty list** by putting the `listLength > 0` skip on the action BEFORE it and `skipCondition: isPrevActionSkipped` on the animateBox.
- **`startClip`/`endClip` bracket a recordable clip** — they don't play or stop music. Music is `sounds.list` with `soundboard.music_*`; there's no stop action.
- **Card shapes:** standard portrait = `0.773` (widget `"0.77"`); landscape text cards = `1.6` (createCard float `1.6`, widget string `"1.6"`, art 800x500). Text cards: at most 3 widget columns (4 only at the max player count).

## 7. Trick-Taking Games

- **Ordinal Roles for Trick Order:** Use fake ordinal roles ("1st", "2nd", "3rd", "4th") to show each player their trick position. Cache an `ordinal` dict (`{"0": "1st", "1": "2nd", ...}`) in `beforeLoopActions`. At trick start, run a `parallel` "Show Order" group calling `showFakeRole` per player. Compute each player's ordinal as `getCachedObjectValue(ordinal, remainder(numPlayers + spaIndex - indexOf(players, trickLeader), numPlayers))`. Copy the pattern from Emeralds.
- **Standard Wood Background:** `"cardBackgroundImage"` in `visualSettings` and `createGenericCardWidget`'s `"backgroundImage"` both → `https://res.cloudinary.com/liars-club/image/upload/wood_qbegm0.jpg`. Used in essentially all trick-taking games.
- **Spectator→Player: Rebuild Player-Specific Content:** `turnSpectatorToPlayerActions` must rebuild any player-specific labeled decks. Compute the new player's index with `indexOf(players, newPlayer)`, re-label their slot, clear old cards, and create fresh content for that slot.
- **Card Play Location:** Cards go to the central widget unless the widget is needed for something else — then use player videoboxes.
- **Bidding UX:** Give each player a `createVote` to declare their bid, then put bid cards in their videobox to track progress. Some games warrant a different approach depending on whether bids are discrete values, ranges, or sequential.
- **`updateScore` Payload Structure:** `scores` is an array of entry objects: `list` (player IDs), one of `score` (set) or `delta` (add), and optionally `secondScore: true` (boolean flag). Never set `secondScore` to an integer. Never initialize scores to 0 — they default to 0.
- **Reset secondScore Every Round Unconditionally:** Put the secondScore `updateScore` (score: 0, secondScore: true) in the unconditional End Round group, not the conditional Reset Scores group.
- **`nextPlayer` Selector:** Params: `playersList` (type `cached`) and `playerId` (type `cached`). Returns the next player ID in the list, wrapping around. Do not use `players` or `current` as the param names.
- **Player-Count-Dependent Card Sets:** Name sets by integer count (`"3"`, `"4"`, etc.). Pass `numPlayers` as `set` via `cached` — Ludio converts to string for lookup, eliminating any `ifElse` branching.
- **`flipOverTopCard`:** Required payload: `deck` (string). Optional: `delay` (seconds). Use `parallel: {qnt: N}` to flip N decks simultaneously. The correct way to animate a face-down deck reveal.
- **Second score = tricks won this round** (`"($1)🃏"`), main score = the game total. Update it on every trick win and reset it unconditionally at round end, where the cards are recalled.
- **Trick-winner sound and animation go to all players** (`playList.0: players`), with no notification after each trick — the table and the animation already say who won.
- **Ask to play again EVERY round** in trick-taking games (Emeralds, Roundabout, Willpower), even when the original is "first to N".
- **Card faces:** filled in the suit colour, rank once, suit name once, no corner indices.

## 8. Drawing (Whiteboard Widget)

- **`createDrawing`:** Launches a collaborative whiteboard. Required: `actors`, `question`, `terminationCondition` (`"get_all"`). Key optional: `duration`, `capture` (saves result URL to `lastActionResult.url`), `private`, `vertical`, `colors` (palette list), `tools` (whiteboard implements — a whitelist of `pen`, `eraser`, `circle`, `circleFill`, `rect`, `rectFill`, `fill` (paint bucket: the actor picks a colour and clicks inside an enclosed area, which is filled with it); those seven are the whole list; omit it to keep the default toolset, and note an empty list leaves players nothing to draw with). **Undo needs no field:** actors always get an Undo button that removes their own last stroke, shape or fill (never other players'), disabled when they have nothing to undo or the drawing is finished; never list `undo` in `tools`. Supports the sound triplet fields. For multiple simultaneous teams, wrap in `"parallel": {"type": "smart", "qnt": numTeams}` and use `spaIndex` to select the team. Display captured URL via `createNotification` with `preset.image`.
- **`startClip`:** Marks start of a highlight recording. Required: `title` (usually formatted with round number). No result saved to cache.
- **`takeWidgetScreenshot`:** Captures the central widget and files the image under `title` (required). The uploaded image lands in **`lastActionResult.cloudinaryUrl`** — feed it straight into the next action. It can show players' faces, so it is **not** for `createMoment` (use `withScreenshot: true` there).
- **`createMoment`** (reworked 2026-12-02): saves a moment of the current game to the Moments feed. Moments appear in the feed **only after the game ends**. *(validator checks all of the below)*
  - `description` (string, **required**): the moment's text.
  - `withScreenshot` (boolean): a screenshot of the game screen **with every face hidden**, used as the image. If the screenshot fails, the moment isn't saved. **For any screenshot of the call, use `withScreenshot: true`.**
  - `mediaUrl` (string): an image the game already has, e.g. a drawing (`createDrawing` `lastActionResult.url` saved to cache) or an album. Ignored when `withScreenshot` is true, so set only one.
  - `visibility`: `"public"` or `"players_only"`. Omitted = public in calls listed in the public lobby, otherwise players_only.
  - **Never pass a `takeWidgetScreenshot` result as `mediaUrl`**, directly or through a cache var: that screenshot shows players' faces. (This replaces the old advice to do exactly that.)
  - **`list1` / `list2` are no longer used.** Moments are per game now, not per player pair. Remove them when you next touch a game; the validator warns while they remain. As of 2026-12-02 the 9 prod games with a moment (Caption Contraption, Photocopy, Who Drew That?, Sketch Off, Main Event, Frantic, Contour, Sketchophone, Sound Act Draw!) still carry them, harmlessly. All nine use `description` + their own drawing as `mediaUrl`, which is still correct.
  - Example: `{"key": "createMoment", "payload": {"preset": {"description": "The final showdown!", "withScreenshot": true}}}`
- **MonsDRAWcity is implementable** using `createDrawing` for the drawing phase and Cloudinary for prompt images. The main challenge is uploading the prompt images to Cloudinary.
- **Guess chat: skribbl-style draw-and-guess** (2026-12-02). The blueprint is the dev setup **"Drawing chat"** (`dev.ludio.gg`, `ecfa904d-2c02-45a4-9702-69fbd89dd232`; open GET). Copy its wiring rather than inventing it. *(validator registers all four pieces and checks the wiring)*
  - **`openGuessChat`** `{chatId}` opens the chat. Call it once in `beforeLoopActions` with `keyboard` (a language code, `"en"`, from a strings variant), then at the start of each turn with `nextDrawer` = that turn's drawer.
  - **`createGuessChat`** runs ONE guesser's chat for the turn. Required: `chatId` (same as opened), `actor`, `answer` (the secret word), `drawer`. Optional: `question`, `duration`, `resultDuration`, and tuning dicts built with `createDict` in `beforeLoopActions`:
    - `hint {every, max, keepHidden}`: reveal a letter every N s.
    - `scoring {guesser {max, timeDecay, fullPointsFor, min, placeBonus, attemptPenalty, freeAttempts, minPoints}, drawer {share, perGuess}, roundTo}`.
    - `closeGuess {minLength, maxDistance}`: "close!" feedback.
    - `bots {guessChance, intervalSec: [min,max], startDelaySec}` and `botWords` (decoy guesses).
    - `drawerLeftTimeout`.
  - **Shape of a turn:**
    1. A "Pick word" group: `openGuessChat` with `nextDrawer`, then a private `createVote` (`suppressHistory`, `revealResults: false`) of 3 words for the drawer.
    2. A "Draw" group with `parallel: {"type": "independent", "isLast": false}` holding `createDrawing` (`terminationCondition: "time"`, `duration: 0`, `vertical`, **`advanced: true`**; `advanced` is new, exact meaning unconfirmed). Being independent, the drawing stays live while the next group runs.
    3. A "Guess" group with `parallel: {"type": "smart", "qnt": numGuessers}` and `createGuessChat` `actor = selectElement(guessers, spaIndex)`, then `updateScore` from **`lastActionResult.actor` / `.points` / `.drawerPoints`**.
    - Scoring happens inside the chat; the game just applies the result.
  - **`getWordList({name})`** returns a server-side word list by name: `guess-chat-en`, `-movies`, `-actors`, `-tv-shows`, `-music`, `-disney`, `-harry-potter`, `-halloween`, `-sports`, `-animals`, `-food`, `-places`, and `guess-chat-doodles` (words a bot drawer can draw). The name comes from the strings variant (`wordList`).
  - **`getScoreTable()`** (no params) returns the score table as text; the blueprint uses it as the final results notification's `text`.
  - `changeLayout` also takes **`maxPercent`** (blueprint: `HIGHLIGHT`, `VERTICAL`, `maxPercent: 60`), presumably the share of the screen given to the highlight area.
  - The blueprint still has a voice tutorial; drop it (no in-game tutorials since 2026-11-26).

## 9. Design Conventions (Ankit's play-test standards)

These come from Ankit's play-test reviews of the 2026 batch. The game logic was rarely the problem; the feel was. Apply them before a game reaches play-testing. Most are automated in `scripts/review_patterns.py` — reuse it in new generators rather than hand-applying them.

**Every new game ships with**
- A Quick Rules carousel (no in-game tutorial since 2026-11-26; `scripts/quick_rules/GUIDE.md`).
- Spectator ↔ player transitions wherever the roster can change (§5).
- Copy hoisted into `gameInitOptions.strings` and the modal palette in `visualSettings` from day one (`recipes/variant-refactor.md`).
- A Describe JSON with 2–4 tags taken only from tags already on production (see `Workflow.md`), and its own banner.
- Content banks (prompts, words, questions) delivered as reviewable JSON before the game JSON is written.
- Smart bots on multi-card turns (`recipes/smart-bots.md`).

**Feedback is sound + animation, not notifications**
- Every meaningful event (a card played, an auction won, an attack, a bank, someone out) gets its own sound AND a Lottie on that player's camera (§6 for the timing).
- Notifications only for: the one critical event of the game, private information (a Peek), and start/end. A notification about a card shows that card's image. Never repeat what is already on screen (a score, the card just drawn, "X passed", "a miss!", "X takes a turn", "teams are set").
- Secret-info notifications need ~15 s.

**Pace**
- Snappy by default: arrows 1 s, per-step highlights 0.5 s; extra hold only on the critical moment.
- Card-game turns 25–30 s; other timed turns 30–60 s, and a timeout passes the turn rather than costing a row or a point.
- Untimed = the action has no `duration`. Host set-up is one untimed choice where possible (a grid of option cards), not a chain of timed votes.
- Kill stray reminder sounds and their auto-gaps.

**Use the board**
- Everything is a card. No control rows or button decks on the board: turn choices are action cards dealt to the current player (DRAW, DISCARD, …) in the same `playCards`, recalled at turn end. A "continue" click reuses the top-left deck and the prompt says so.
- Reveals happen ON the board (`flipOverTopCard`, a card moved face-up onto a deck), not in a notification. Show the question and answer as cards when there's room. Keep revealed or matched items on the board, re-coloured, with the deck labelled by owner.
- What's been played stays visible: one inspectable pile per player (counter, name label) in TURN order, or one shared play pile for Switcheroo-style games. Hide utility piles (spent, discard) and rarely used decks; no videobox decks unless they show something.
- Collected cards go in the HAND (unplayable) so players can see them, not a face-down videobox pile. Reference cards (a scoring guide) are a card in every hand.
- Fewer rows → bigger cards; widen the board with `changeLayout.percent` (60–70% for big boards). `enlargeOnHover` on every deck and card. Hand background = the board image (`cardHandBackgroundImage`), never plain white. Board backgrounds can carry meaning (Betterbox's red and blue halves).
- Deck labels are short and live ("4 green cards left", "Up for auction", owner names); on dense boards a symbol only.
- A player's state in their video box is ONE summary card, not a stack.

**Flow**
- Call sub-units "rounds", never "games" — the whole session is the game. Rotate the first player every round.
- Play-again vote: every round by default (and always for trick-takers); every N rounds (N = players) only for creative games with a rotating role, tracking who has had a turn as a set so joins and leaves work. Long games (15–30 min) are ONE game: no rounds, no vote.
- Before the play-again vote, an untimed host `selectCentralWidgetDeck` on the top-left deck (`pulse: false`) so people can look at the board. Show everyone's submissions together at round end.
- Re-sort cameras by score after each scoring beat (`orderByScore desc` + `changeLayout`).
- Rotating role (cluegiver): a red border for the whole round plus a themed animation on their camera, not a "new X" notification. "Cluegiver" is one word.
- Say the host's name in host-only prompts ("Ankit, click…"), not "Host, click…".
- Eliminated players are not killed — give them a blue border so they keep talking.
- Inputs are public unless secrecy matters (`private: false`). Number inputs default to 0, never -1; no placeholder text. `changeLayout VERTICAL` right before a `createInput`.
- Votes on a drawing or answer: everyone votes, including the author, and the author's vote is discarded afterwards. Reveal like Caption Contraption: music, arrows from voters to author, highlight the card. Guessing games don't reveal answers mid-round if that narrows the rest.

**Team games**
- Random teams; joiners go to the smaller team; every team keeps its colour border all game, and whose turn it is shows by POSITION (`changeLayout` top = acting team). `orderByTeam` before layouts. Red stays left, blue right, before every input.
- A team of 2+ deciding together gets a breakout room for its turn (`createConversationGroup` members = team, then `destroyConversationGroups`) and a `scope: "team"` input.
- Big-lobby turn games go team-based: cap the number of teams via `rolesPreset`; each team picks a clicker once with Fishbowl's first-press "ME!" vote (untimed, with a reminder sound to that team).
- Collaborative games never say "team" in their copy.

**Social deduction**
- Your camera always shows the role you currently hold (`setRole` + `showRole` to self as roles move).
- Reveals: the votes FIRST, one arrow per voter in seat order (a `repeat` of `drawArrows` with a single `{voter: [target]}` and a whole-number `duration`, then an `emptyAction` `delay` of the same length — Mafia Shootout). Then the roles, group by group in resolution order, each with its own sound. No vote-summary notification or `isAnnounceOnly` line: `createVote` already logs who voted for whom (Ankit 2026-10-11, Lunch Thief).
- **Night phases look like Royal/Hungarian Mafia:** at lights out, `changeBackground` to `images/mafia_hungarian/background_night.png` with the `go_to_sleep` sound (`classic_mafia/sounds/night.mp3`, `waitForSoundEnd: true`). End the night with Royal Mafia's `createConfirmation` ("Are you ready to move on?", `passCriterion: "two-thirds"`, `timer: 30`, `wake_up` gong), so liars get a moment to prepare. Then switch back to the day background.
- **`drawArrows.duration` must be a whole number.** `1.5` hung Lunch Thief on the first arrow; every working game uses 1, 2, 3, 5 or 6.
- Players who wake at the same time share a private breakout room where they can SEE but not HEAR each other: `createConversationGroup` with `video: true, audio: false, private: true` and members = the awake set, then `destroyConversationGroups` (the Royal/Hungarian Mafia night). If a hidden role may or may not act in that room, give every occupied wake-up the same fixed timeline (a `terminationCondition: "time"` vote for the actor, an equal `delay` otherwise), or the length of the room gives the role away (Lunch Thief).
- **A secret night action must not be visible from the outside.** Ludio may show that someone has a pending action, so give EVERY player a private vote at the same moment, every turn, including empty ones.
  - Run the decoy and the real actions side by side as Royal Mafia does: consecutive groups each marked `parallel: {"type": "independent"}`, the last one with `"isLast": true`, every vote `private: true` with `terminationCondition: "time"` and the same `duration`. Skip conditions go on the actions, not the groups.
  - Lunch Thief's decoy is one trivia vote with `actors: players`, and `getVotersByAnswer` gives who got it right. Fetch the questions once in `beforeLoopActions` with `getTriviaQuestions` (`qnt`, `minDifficulty`, `maxDifficulty`), exactly as Team Trivia does. Each question is `{question, options, answer}`, where `answer` is the index of the right option. Read a question with `selectElement` first, then `.options`.
  - A per-player `parallel: smart` decoy (one single-person vote per iteration) was tried first and errored right after the first hour started.
- `animateBox` plays on cameras everyone can see. Never animate a secret value onto someone's box (a die landing on their number): animate a value-less version for all, and send the value in a private notification.

**Content and copy**
- American spelling everywhere: strings, rulebooks, card labels, text drawn on art (`review_patterns.americanize`; word banks need the per-word map).
- No flavour without game effect (no decorative roles), no designated reader or knower when the system can hold the secret.
- Content quality is the game for quiz-style games: varied, fun-to-read items, not one template repeated.
- Bots bluffing in Balderdash-likes write the real answer unless their goal says the answer must be FALSE.
- Simplicity wins: ship the simple version first (Letterbox's letter-card input was tried and reverted as clunky).

**Smart bots**
- Give bots the game state as text in a computed `aiBotContext.goal` (keep `formatString`s to ≤ 5 placeholders).
- Intelligence on the action itself; a menu choice (spin / buy / solve) stays random.
- Fast picks use a non-thinking model.
- **Reasoning models work (2026-11-04):** `gameInitOptions.aiBotReasoning` sets the thinking effort, next to `aiBotModel` / `aiBotVisionModel` (OpenRouter ids). The staging "Pitfall · AI reasoning demo" (`a2192668`) runs `anthropic/claude-opus-5.5` at `"medium"`; the other levels (`none`, `minimal`, `low`, `high`, `xhigh`) are OpenRouter's names and unconfirmed in Ludio.
- **Bot chat (devs, 2026-11-26):** `gameInitOptions.aiBotChat: true` turns chat on for AI bots in that setup (off by default). Bots then reply when someone mentions them by name in the common chat.
  - To have bots comment after their OWN moves, add a `chat` block to that action's `aiBotContext` (in `payload.preset`): `"aiBotContext": {"enabled": true, "goal": "…", "chat": {"probability": 0.5, "goal": "…", "maxLength": 120}}`. **The action must be an AI move (`enabled: true`) with a model set**: with `enabled: false` (random move) no chat fired in Ankit's Emeralds test, 2026-11-26. `probability` = chance of a comment per move, `goal` = what the comment is for, `maxLength` = character cap.
  - How a bot talks comes from its persona's tone of voice and behaviour (`/admin/bots`, `scripts/bot_personas/`); the chat `goal` says only what to talk about.
  - Write chat goals like any goal: a one-line rules summary, what just happened, one short in-character line. In card or hidden-role games add "never reveal or hint at your hand / role", and end with `common.FREE_TEXT_RULE` (no em-dashes).
  - Keep probabilities low on actions that happen every turn (Emeralds: lead 0.3, follow 0.2; a rarer Topaz steal 0.6), or a full table talks over itself.
  - First trial: Emeralds prod `46685842`, 2026-11-26 (`scripts/ai_bots/build_emeralds_chat.py`): AI moves on `deepseek/deepseek-v4-pro-0813` (vision `xiaomi/mimo-v2.6-pro`, as BLANK in 4 Words / Rhyme Time) with simple move goals. **Result: chat fired**, but bot turns felt slow on that model, and the chat UI itself needs work on the app side (not the game JSON). All AI settings were then removed; Emeralds is back to its pre-chat JSON, and the script can re-apply it. Next time, use a fast model for every-turn moves (e.g. `xiaomi/mimo-v2.6-flash`).
- **`setMasterClue` result:** `lastActionResult` has `team`, `clue`, `number`, `targetWords` (the words the Guide meant) and `reasoning` (the bot's reasoning, as text). The last two only come from an AI Guide, so read them with `getObjectField` + `defaultValue`. Pitfall logs them into a list and announces it after the game (`scripts/ai_bots/build_pitfall_ai.py`).

**Launch hygiene**
- Rulebook summary: 1–2 sentences, about 130 characters at most.
- The rulebook states end conditions exactly ("the pile is empty AND a hand is empty") and what each odd card is for.
- Tags only from production, plus "new" at launch; never "filler".
- A rename touches the name, welcome, clip titles, rulebook title, Quick Rules slides AND the banner art.

## 10. Before Calling a Game Done

The validators (`validate_game_json.py` on the game, cards and describe JSONs) catch the structural rules. These are the design-level ones they can't — walk them explicitly, item by item, and fix any miss before saying done (for a small tweak to a shipped game, only the items it touches):

- **Every game:**
  - Notifications only where nothing on screen says it (§9).
  - Sound + animation timing (§6), and empty-list guards on `animateBox`.
  - `showScore` called once, with a live second score.
  - Host names shown via `getPlayerNamesByIds`.
  - Win condition = highest score for host-ended games.
  - Default team colours, turn border `"red"`.
  - Rethemed name (only Hearts and Euchre keep their original names).
  - No `startClip` used for music.
  - Describe JSON valid, with production tags and the right engine `url`.
- **Card games:**
  - Layout / image row / open hands for the board height (§3).
  - `cardHandBackgroundImage` set.
  - Playability enforced with `playable: availableCards`.
  - `getCardField` only inside `playCards`.
  - postHandler result shapes.
  - Action loops are bare `[]` with an unskipped `isActionLoop` write.
- **Cards JSON:** required fields, sets as frequency dicts.
- **Round-based:** the Emeralds play-again vote, with the `reset` clear if it is ever skipped.
- **Roster can change:** the spectator ↔ player checklist (§5).
- **Trick-taking:** two-score model, trick sounds to all, play again every round (§7).
- **Mafia variant:** money / flags / buyout conventions (§5).
- **Parallel blocks:** per-action skips, precomputed dicts, no shared scratch (§4).
- **Quick Rules carousel:** if you changed a live game's rules, logic, decks, card art, banner or wallpaper, run `/usr/bin/python3 scripts/quick_rules/qr_drift.py check <slug>` and update its Quick Rules GIFs (how: `scripts/quick_rules/MAINTAINING.md`). New prod games get a carousel too (`scripts/quick_rules/GUIDE.md`).
