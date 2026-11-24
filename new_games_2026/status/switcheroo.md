# Switcheroo — build status (2026-09-20)

## 2026-09-30 visual pass (Ankit's play-test notes) — pushed to staging

The "What a round does" section below predates this pass. Where they differ, this section wins.

- Turn border is red `#D83232` (it was teal). The same change went to 12 other batch card games.
- The second score is `($1)🃏`, the joker format BS, Fugitive and Euchre use.
- The only notifications left are the welcome, the tutorial, the end-of-game winner, and a 6-second
  "X reached 500+ points! Host, your call!" card when that happens.
  Every other event is now a sound plus an `animateBox` on the camera it affects:
  - Skip: the skipped player.
  - Reverse: whoever played it. At 2 players a Reverse counts as a Skip.
  - Wild: whoever picked the color.
  - Draw Two / Wild Draw Four: the player who takes the pile.
  - Last card: a siren.
  - Round win: the winner animation plus a fanfare, then a 4-second beat.

  Gone: the round-start notification, "No luck - you drew X", "takes N cards", "LAST CARD!" and "goes out +N".
  Assets are listed in `scripts/switcheroo/assets.md`.
- The widget is `[1,2]` (draw pile + discard). While a wild's color is picked it is re-created as `[2,4]`:
  `pad_left, stock, discard, pad_right` over the 4 swatches. The pads are empty decks with a transparent
  `emptyImage`. After the pick it goes back to `[1,2]`.
- To confirm in Ankit's test:
  - Re-calling `createGenericCardWidget` mid-turn to change its shape. Expired and Kryptonite do it between phases.
  - The 0.5-second skip animation is long enough. This depends on whether `animateBox` loops.

Retheme of the public-domain shedding game Crazy Eights (pagat rules; UNO is its commercial descendant — mechanics
only, none of UNO's look, palette or name). 2–8 players, 5 mins/round, tags `card game, card shedding, filler`.
Match the top of the discard pile by colour or number/symbol, spring Skip / Reverse / Draw Two / Wild / Wild Draw
Four on your neighbours, first to empty their hand scores everyone else's cards. Built from Pickle's skeleton
(imported deck, computed `playableInclude`, standard kit + hoisting, spectator transitions), Rainbow Blackjack's
face-down draw pile, Expired's move-top-card-by-name + `selectCentralWidgetDeck` with `defaultSelect`, and
Piranha's refill-from-discard (Piranha itself is a bucket-matching shedder with no reversal — its raw is saved at
`new_games_2026/templates/piranha.json` + `piranha_describe.json` for reference).

## Where it is

| | |
|---|---|
| Staging setup | `f0ba052d-28f3-4a99-920a-eb04c7d142a1` on https://ptr.ludio.gg — name now **Switcheroo** (was "Switcheroo (WIP)", a Pickle copy). Raw + describe PATCHed, re-GET byte-equal to local. |
| Deck | **`a4ac3a31-291c-421f-a37a-6110fbba30bd`**, `script.name` = `switcheroo_cards` — no row existed (`GET /api/deck` checked first), so one `POST` (201); read-back equals `game_jsons/switcheroo_cards.json`; exactly one row with that name. |
| Game JSON | `game_jsons/switcheroo.json` — **0 errors / 0 warnings** (template `pickle.json` baseline: 0 / 0) |
| Cards JSON | `game_jsons/switcheroo_cards.json` — 0 / 0 (108 cards: 104 in set `all` + 4 in set `swatches`) |
| Describe | `game_jsons/switcheroo_describe.json` — 0 / 0; url `dist_cards` (createDeck / createCustomDeck / createGenericCardWidget / dealDeck) |
| Generators | `scripts/switcheroo/gen_switcheroo_images.py` (Pillow art + Cloudinary upload + contact sheet, run with `/usr/bin/python3`), `gen_switcheroo_cards.py` (deck), `gen_switcheroo.py` (skeleton → game JSON), `push_staging.py` (snapshot → deck POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only; snapshots in `staging_snapshots/`) |
| Content bank | none needed |
| Assets | Cloudinary `images/zee_games/switcheroo/`: `banner.png` (1080², four fanned cards over the swap-arrows mark, no text), `wallpaper.png` (1600×900 pale lavender with faint swap marks), `cardback.png` (500×750 charcoal, swap arrows + "SWITCHEROO"), 48 colour faces `<colour>_<1-9|skip|reverse|draw2>.png`, `wild.png`, `wild4.png`, 4 swatches `swatch_<colour>.png`. 57 uploads, all version-less URLs, bytes sha1-verified against the live URL. Map in `scripts/switcheroo/switcheroo_images.json`; contact sheet at `scripts/switcheroo/out/_contact.png`. |

Play: `https://ptr.ludio.gg/?setup=f0ba052d-28f3-4a99-920a-eb04c7d142a1` (not opened by me — no live test, per brief).

## The deck (104 cards + 4 swatches)

Four colours — **Pink / Teal / Orange / Purple** (deliberately not UNO's red/yellow/green/blue; the faces are a
colour-tinted panel with a white numeral, no oval, words on the action cards: "SKIP – next player misses a turn",
"REVERSE – turn order flips", "+2 DRAW TWO"; wilds are charcoal with four-colour diagonal stripes).

| per colour | copies | points | | | |
|---|---|---|---|---|---|
| 1–9 | ×2 each (18) | face value | **Wild** | ×4 | 50 |
| Skip, Reverse, Draw Two | ×2 each (6) | 20 | **Wild Draw Four** | ×4 | 50 |

4 × 24 = 96 + 8 = 104. Two copies of everything (the brief's "1–9 plus one of each action" is only 56 cards —
8 players × 7 is already 56, leaving no draw pile). Hands of 7 for every player count (Crazy Eights deals 5, UNO 7;
7 keeps rounds ~5 min at 2–4 players and 8 × 7 = 56 leaves a 48-card pile). Every card has a unique name
(`pink_7_a`, `teal_skip_b`, `wild4_c`), fields `colour / value / kind / points / weight` (weight sorts hands by
colour, then number, actions, wilds last). The 4 swatch cards (`swatch_pink` …) sit permanently on the table as
the colour picker after a wild.

## What a round does (one gameLoop iteration)

1. **Round setup** — `currentIdx = indexOf(players, starter)`, `direction = 1`, `pendingDraw = 0`; `shuffleDeck stock`;
   `dealDeck` 7 to everyone (`weight asc`); secondScore = 7 for all; `startClip`; widget `[1,6]` = draw pile
   (face-down custom deck with counter + cardback, label "Draw pile"), discard pile, 4 swatches.
2. **Flip start card** (`[]` loop) — top of the stock (`getDeckCards(stock)[0]` by name, Expired pattern) to the
   discard; repeats until a NUMBER is on top (action/wild starts are simply buried under it). Sets
   `currentColour` / `currentValue` from build-time dicts keyed by card name.
3. **Round start** — discard label "Colour: Teal"; 6-s card "Round N – Bob starts / The top card is Teal 7".
4. **Turn loop** (`[]`):
   - *Turn start* — `currentPlayer = players[currentIdx]`; legal set computed as explicit hand-card NAMES:
     `colourHand ∪ valueHand ∪ wildHand ∪ (wild4Hand if no colour match)`; while `pendingDraw > 0` only
     `namesByValue[stackValue]` (Draw Two on Draw Two, Wild Draw Four on Wild Draw Four). `canPlay`, prompt.
   - *Take the penalty* (stacking, nothing to stack) — refill stock from the discard if short (all discards to
     stock, top card moved back by name, shuffle), deal `min(pendingDraw, stock)`, 4-s "Bob takes 4 cards!"
     (punch sound), `pendingDraw = 0`, turn over.
   - *Draw a card* (nothing fits) — refill if empty, deal 1, `drawnName = afterNames − handNames`; if it fits
     (colour / value / wild) it becomes the only playable card with the prompt "the card you drew fits – play it!",
     otherwise a 3-s private "No luck – you drew Teal 4" and the turn ends.
   - *Play a card* — `playCards` onto the discard, `playableInclude.cards = playableNames`, 25 s (1 s if
     disconnected), `playOneRandomCard`. Then the state update: colour/value/kind from the dicts;
     Draw Two → `pendingDraw += 2`, Wild Draw Four → `+= 4` (stack kind remembered); Reverse → `direction = −direction`
     (at 2 players it is a Skip instead); Skip → `steps = 2`; `roundOver = hand empty`, `lastCard = one left`.
   - *Pick a colour* (after a wild, unless that was the last card) — `selectCentralWidgetDeck` on the 4 swatch
     decks, actor = current player, 15 s, `defaultSelect` = the current colour's swatch; result
     `{userId: deckId}` → `swatchColour[deck]`.
   - *After play* — discard label refreshed, pop / swap sound by kind, and the **automatic "LAST CARD! Bob is down
     to one card!"** 3-s card with a drum roll when a hand hits 1.
   - *Next turn* — secondScore = current hand size; `currentIdx = (idx + steps·direction + 2n) mod n`;
     loop ends when `roundOver`.
5. **Count the other hands** (repeat over players) — `sumAllElementsList(getObjectFieldList(playerHand, "points"))`
   per player, totalled into `roundPoints` with a "<b>Bob</b>: 3 cards, 27 points" line each (winner excluded).
6. **Score the round** — `updateScore` winner += `roundPoints`; winner animation + success sound; 10-s
   "Bob goes out! +NN points" card listing the hands, plus "<names> reached 500+ points – the classic game ends here.
   Host, your call!" when anyone is at 500+.
7. **Play again vote** (Emeralds host vote, widget hidden) → **Reset scores** → **End round** (secondScore → 0,
   `recallCards players → stock`, `discard → stock`, `removeWidget`, `endClip`, `starter = nextPlayer(starter)`,
   `currentMinScore`; `checkWinCondition` here) → **Change players** (both spectator flags; `players`/`numPlayers`
   recomputed, `starter` falls back to `players.0` if they left).

## Rules decisions (say-it-out-loud items)

- **Last card = automatic announcement, no catch rule.** When a player goes to one card the engine posts
  "LAST CARD! Bob is down to one card!" to everyone with a drum roll. I did not build the 5-s "Last card!" vote +
  parallel "Caught you" vote: it needs a dependent parallel block racing two timed votes (unverified pattern in the
  2026 builds), it punishes AFK/disconnected players for a click race, and the engine already knows the hand count —
  the announcement keeps the tension without the argument. The rulebook says so.
- **Stacking is on** (brief: "Draw Two/Four stack onto the next player"; research lists it as the signature Crazy
  Eights mechanic): a pending Draw Two can only be answered with a Draw Two, a pending Wild Draw Four only with a
  Wild Draw Four; if you hold one you must play it (the hand lights up only those); otherwise you take the whole
  pile and miss the turn. The stacked card's colour becomes the current colour (a stacked Wild Draw Four asks for
  a colour).
- **Must play if able** (Crazy Eights "force a play" house rule / UNO's voluntary draw dropped) — no "draw anyway"
  button, so a turn is one click.
- **Drawn card that fits must be played** (UNO says "may"); a drawn card that does not fit ends the turn (no
  draw-until-you-can).
- **Wild Draw Four legality is enforced** (only when you hold nothing of the current colour) by the playable
  filter; the challenge/bluff rule is therefore dropped.
- **Reverse with 2 players acts as Skip** (both rule sets).
- **A special card as the final card has no effect** — the round ends immediately (Crazy Eights rule; UNO would
  still make the next player draw). Cards in hand are scored as they are.
- **Start card is always a number** — action/wild flips are buried and re-flipped (UNO applies them; this keeps
  turn 1 simple).
- **Scoring**: winner takes number face value + 20 per Skip/Reverse/Draw Two + 50 per wild from every other hand.
  **500 does not end the game** — like Pickle's 21, it is `classicEnd` and only adds the "Host, your call!" line;
  the host's Emeralds vote decides. Highest score wins (`getPlayersWithMaxScore`).
- **Starter rotates** each round (`nextPlayer` of the previous starter) rather than the winner leading.
- **secondScore = cards in hand** ("7 in hand"), updated after every turn — the hidden-hand game's public count.

## Standard kit / hoisting

- Welcome notification with the host `formatString`; tutorial `createMixVote` in the validator-approved hoisted
  form (Expired/Ballpark/MFT/Pickle), `"Everybody!"` literal in its svc; "Tutorial" group of 4 learner cards (deck,
  your turn with the Draw Two image, the switcheroos with the Wild image, going out) ending in `tutorial:false`.
- Play-again vote + postGame winner notification from Emeralds (hoisted targets/options; `I'M SO DONE` /
  `Reset scores` literals kept in svc). `showScore` ×2 in `beforeLoopActions` (total: highest; cards in hand:
  lowest). `winnersInfo.userIds = getPlayersWithMaxScore`.
- `strings.Default`: 47 keys — every header/text/prompt/label format, `bannerImg` / `wallpaperImg`, vote targets
  + options, `colourNames` / `valueNames` display dicts, post-game copy. Deck geometry (`cardColour`, `cardValue`,
  `cardKind`, `namesByColour`, `namesByValue`, `wildNames`, `wild4Names`, `swatchColour`, deck lists) and
  `classicEnd` are mechanical cache vars, not strings. `visualSettings` lavender palette `#f4f1fa / #2b2b36 /
  #784cbe` + `increaseHandHeight` + wood `cardHandBackgroundImage`; no per-action colours anywhere.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers, `setRole`,
  score ← `currentMinScore`, both `showScore`s, `changeLayout`); `turnPlayerToSpectatorActions` (`recallCards
  oldPlayer → stock`, lists, `changeLayout`). Transitions fire only at the trailing group, i.e. between rounds, so
  a joiner is dealt in at the next Round setup.

## Deviations / things I could not verify without a call

Inherited from Pickle (wave 2, itself untested) — re-listed:
1. **`playableInclude.cards` with a computed list of hand card names** — Braggart (play-tested) uses the cached
   dotted form `playableInclude.suits`, Nothing but Net (prod) uses `playableInclude` `{cards: [...]}`; together
   they are new. The list is intersected with the hand so it never names a card the player does not hold. If the
   filter ignores `cards`, every card becomes playable (honour system) — first thing to watch: only matching
   cards should light up.
2. **`playOneRandomCard` respecting `playableInclude`** — unverified; a timed-out player may otherwise play an
   illegal card (the state update still works on whatever lands, colour/value follow the played card).
3. **Card objects from `playerHand()` exposing the deck's custom fields** (`name`, `points`) to
   `getObjectFieldList` — Expired/Pickle read custom fields the same way; `getCardField` on the played id is the
   Braggart pattern.
4. **`intersect` / `unique` / `concat` (4 args) / `listsSubtract` / `sumAllElementsList` / `minValue` on
   name/number lists, and `getCachedObjectValue` with a cached string key against build-time dicts** — MFT/
   Ballpark/Pickle shapes, unverified at runtime.
5. **Cached `duration` / `notification` / `header` / `text` / `label` / `qnt`** on `createNotification`,
   `playCards`, `createCustomDeck`, `dealDeck` — the universal preset/cached/computed merge.
6. `checkWinCondition` on End round rather than on the vote group; `testData` on the staging setup (from the
   Pickle copy) left untouched.

New in this build:
7. **Top of the stock = `getDeckCards(stock)[0]`** (Expired's bury pattern) for the start-card flip and the refill
   top-card restore. If the engine's "top" is the LAST element the flip still works (whatever card gets named is
   the one moved and tracked — only which card it is changes).
8. **`moveCards` deck→deck with `qnt: 1` + `cardNames`** for the flip / refill / swatch placement (Expired, Not My
   Problem) and **without `cardNames`** for the whole-pile moves `pool → stock`, `discard → stock` (Rainbow
   Blackjack, Pickle).
9. **Refill sequence**: `discard → stock` (everything), then the remembered top card `stock → discard` by name,
   then `shuffleDeck stock`. If the discard holds only its top card (pathological: everyone hoarding), the stock
   stays empty and the draw is `min(pending, 0) = 0` — `dealDeck qnt 0` is unverified; the turn simply passes.
10. **`selectCentralWidgetDeck` restricted to the 4 swatch decks with a computed `defaultSelect`** (Expired uses a
    preset `defaultSelect: "pass"`); result read as `getCachedObjectValue(lastActionResult, currentPlayer)` per the
    `{userId: deckId}` memory. The swatch decks sit in the widget all game and are only clickable during that
    action (actors = the wild's player). No `postHandler` — the no-click case falls back to the default.
11. **`createCustomDeck` with `facedown: true, counter: true, cardback` for the draw pile inside
    `createGenericCardWidget`** (Rainbow Blackjack on prod does exactly this) — I assume the widget renders it as
    a face-down stack with a count and shows the discard's TOP card face-up after each `playCards` onto it.
12. **`dealDeck` of a single card with `sortBy weight`** — whether the drawn card is slotted into the sorted hand
    or appended is cosmetic.
13. **Draw-branch detection** `drawnName = listsSubtract(afterNames, handNames)` relies on unique card names
    (they are) and on `playerHand` reflecting the deal immediately in the same group.
14. **Widget `[1,6]`** (draw pile, discard, 4 swatches) — untested layout at 8 players with a 7-card hand below.
15. **`equals` on player-id strings** (`countPlayer == roundWinner`) and on the direction arithmetic
    `remainder(idx + steps·direction + 2n, n)` with `direction = −1` via `negate` — plain integer math, should be
    fine.
16. The `secondScore` ("N in hand") is only updated for the acting player each turn; penalty draws are covered
    because the penalised player IS the acting player.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), round card (6 s), penalty card (4 s, it
  changes a hand), private "no luck" (3 s, actor only), LAST CARD (3 s), round result (10 s), winner. Ordinary
  plays are sound + highlight + hand count only.
- feedback_animatebox_empty_list → ✓ `animateBox` on `roundWinner`, set the moment a hand empties; the loop only
  exits on `roundOver`.
- feedback_showscore_usage → ✓ once (+ secondScore) in beforeLoop; re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ `playableInclude.cards` = colour ∪ value ∪ wilds (∪ wild4 if no colour
  match), or the stack kind only, or the drawn card only — computed before every `playCards` (item 1 above).
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors / feedback_game_naming → N-A single team / ✓ own name, copy, palette and art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in End round.
- feedback_card_game_required_setup → ✓ table decks `public`, `changeLayout HIGHLIGHT/VERTICAL 45`,
  `setImagesRow` transparent 230 + `increaseHandHeight`, `showAllPlayersHands` after the deal.
- feedback_card_widget_defaults → ✓ wood texture on widget and hand.
- feedback_create_deck_and_roles → ✓ `createDeck name: switcheroo_cards, set: all / swatches, customName: pool /
  swatch_pool`; roles list with the default player role.
- feedback_card_sets_format / feedback_card_json_required_fields → ✓ `sets.all = {name: 1}` + `sets.swatches`;
  name/label/image on every card; validator 0/0.
- feedback_getcardfield_vs_getobjectfield → ✓ `getCardField` only in the `playCards` svc; `getObjectField` /
  `getObjectFieldList` on deck / hand objects elsewhere.
- feedback_posthandlers_and_duration → ✓ `playOneRandomCard` on the timed `playCards`; `allConnectedUsers`
  duration on `playCards` and the colour pick; the host vote is Emeralds verbatim (120 s).
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score (min), role, lists, layout; no one-off cards (hands are per
  round); starter falls back if they left; leaver's cards recalled to the stock.
- feedback_no_parallel_for_action_loops → ✓ bare `[]` loops (flip, turns) with `isActionLoop` in the last group.
- feedback_parallel_block_patterns → N-A no parallel blocks (the catch-rule race was deliberately not built).
- feedback_voteresult_shape → ✓ no `voteResult.0` scalar reads outside the verbatim kit.
- feedback_select_central_widget_deck_result → ✓ `{userId: deckId}` read via `getCachedObjectValue`.
- describe: five keys, "Switcheroo Overview", `2-8` both fields, `5 mins/round` = `timePerRound`, fixed section
  names, `icon.png`, no `<b>`, square banner, tags from the live prod set → ✓.

## How to play-test it (Ankit)

1. ptr → New call → "Switcheroo" → 3+ players → Start. Expect the lavender welcome with the fanned-cards banner,
   the host's tutorial mixVote, then "Round 1 – Bob starts / The top card is Teal 7" and a 7-card hand sorted by
   colour on the wood strip. The widget shows a face-down draw pile with a count, the discard showing a NUMBER card
   labelled "Colour: Teal", and four swatches. Cameras show `0` and `7 in hand`.
2. Bob is highlighted with "Bob, play Teal or a 7 – wilds always fit." and ONLY teal cards, 7s and wilds light up
   (a Wild Draw Four only if he holds no teal — item 1). Play a number: pop sound, the discard's top card and
   label update, Bob's count drops to 6, the highlight moves left. Play a card of a new colour: the label follows.
3. Give someone a hand with nothing that fits: the pile count drops by one; if the drawn card fits it is the only
   lit card with "the card you drew fits – play it!", otherwise they alone see "No luck – you drew Purple 4" and
   the turn moves on.
4. Play a **Skip** (next player skipped), a **Reverse** (order flips; with 2 players the same player goes again),
   then a **Draw Two**: the next player sees "you can stack a Draw Two – play it, or the 2 cards are yours!" with
   only Draw Twos lit if they hold one, otherwise "Bob takes 2 cards!" (punch) and their count rises by 2 and they
   are skipped. Stack two Draw Twos to see the pile grow to 4.
5. Play a **Wild**: the player gets "click a swatch to pick the new colour" on the four swatches (15 s; timing out
   keeps the current colour); the discard label becomes the chosen colour and the next player must match it. A
   **Wild Draw Four** additionally puts 4 on the next player (only when the player held none of the current
   colour — check it is dark when they do hold some).
6. Run a player down: at one card everyone gets "LAST CARD!" with a drum roll; when they go out: winner animation,
   "Bob goes out! +NN points" listing each other hand ("Alice: 3 cards, 27 points") and Bob's score rises by the
   sum. Host vote (widget hidden): "Keep scores" → round 2 started by the next player; "Reset scores" zeroes;
   "I'M SO DONE" → "<name> wins!" (or "share the win"). Between rounds have a spectator join: they arrive on the
   lowest current score and get 7 cards next round. Optional: play a long round with 2 players so the draw pile
   runs out and confirm the discard reshuffles into a new pile with the top card staying put (item 9).
