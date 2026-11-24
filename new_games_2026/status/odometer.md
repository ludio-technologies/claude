# Odometer — build status (2026-09-20)

Retheme of Odin (Helvetiq, 2024): a climbing / shedding card game. 2–6 players, 5 mins/round, tags `card game,
filler, strategic`. 54 cards — digits 1–9 in six colours — nine each; beat the table with a set of the same size
or one larger, all one number or one colour, worth more; take one card from the beaten set; first to empty their
hand ends the hand and everyone else scores a point per card left. Fewest points wins. Built from Pickle (kit,
hoisting, play-again rounds, spectator transitions) and Emperor (the preHandler climbing loop, pass streak).

## Where it is

| | |
|---|---|
| Staging setup | `62eb52ff-68b9-44ef-8578-6cfb93bd005f` on https://ptr.ludio.gg — name now **Odometer** (was "Odometer (WIP)", a Pickle copy). Raw + describe PATCHed, re-GET byte-equal to local for `raw` and all six describe fields. |
| Deck | **`89ab06ba-2e1e-4d34-a390-102756e96d87`**, `script.name` = `odometer_cards` — no row existed (`GET /api/deck` checked first, 152 decks, none matching), so one `POST` (201); read-back equals `game_jsons/odometer_cards.json`; exactly one row with that name. |
| Game JSON | `game_jsons/odometer.json` — **0 errors / 0 warnings** (template `pickle.json` baseline: 0 / 0; `emperor.json`, the preHandler precedent: 0 / 0) |
| Cards JSON | `game_jsons/odometer_cards.json` — 0 / 0 |
| Describe | `game_jsons/odometer_describe.json` — 0 / 0; url `dist_cards` (createDeck / createCustomDeck / createGenericCardWidget / dealDeck) |
| Generators | `scripts/odometer/gen_odometer_images.py` (Pillow art + Cloudinary upload + contact sheet, run with `/usr/bin/python3`), `gen_odometer_cards.py` (deck), `gen_odometer.py` (game JSON **and** describe JSON from one source), `check_odometer.py` (**the real safety net** — interprets the shipped preHandler trees and asserts 35 rulings, plus a brute-force proof of the value ordering; run it after any rules change), `push_staging.py` (snapshot → deck POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only; snapshots in `staging_snapshots/`) |
| Content bank | none needed |
| Assets | Cloudinary `images/zee_games/odometer/`: `banner.png` (1080², an odometer reading 9-4-2 above the blue 2, 4 and 9 — the rulebook's own example — no text), `wallpaper.png` (1600×900 pale road with faint lane dashes), `cardback.png` (500×750 charcoal, three-wheel odometer at 000), `o_<digit>_<colour>.png` × 54 (500×750: tinted card in the colour, colour name in the bands top and bottom, corner indices, and a charcoal odometer-wheel window with the digit). All version-less URLs, bytes sha1-verified against the live URL after upload (57/57 match). Map in `scripts/odometer/odometer_images.json`; contact sheet at `scripts/odometer/out/_contact.png`. |

Play: `https://ptr.ludio.gg/?setup=62eb52ff-68b9-44ef-8578-6cfb93bd005f` (not opened by me — no live test, per brief).

## The crux: multi-card set play — what I built and why

**preHandler-validated multi-select, not auto-pass.** The player clicks any cards and confirms; the `preHandler`
judges the selection before it leaves the hand and bounces an illegal one back with an error, so they simply
re-pick (`ludio-prehandler.md`, Emperor's pattern). Auto-failing an illegal pick into a pass would punish a
mis-click with a lost turn in a game whose whole skill is choosing the set. Two `playCards` actions, each in
its own group gated on `isLeading` (`minCards`/`maxCards` must be preset literals — Emperor found the engine
ignores computed ones):

- **Lead** — `minCards 1, maxCards 9`, `playOneRandomCard` on timeout (a single card is always a legal lead).
  preHandler: `count >= 1 AND homogeneous AND (count == 1 OR count == handSize)` — one card, or the whole hand
  when it is all one number / one colour (the "instant out" rule).
- **Follow** — `minCards 0, maxCards 9`, no postHandler. **Confirming with nothing selected is the pass**
  (Fugitive on prod uses `minCards: 0` the same way); a timeout is also a pass. preHandler:
  `count == 0 OR (homogeneous AND (count == tableCount + 1 OR (count == tableCount AND setPow > tablePow)))`.
  Everything inside is safe on an empty selection (eager evaluation): no `minValue`/`selectElement` on
  `inputCards`, and the pow sum has a 0 appended.
- `homogeneous` = `listLength(unique(ranks)) <= 1 OR listLength(unique(suits)) <= 1` over `fetchCardsField(inputCards, …)`.
- What landed is read off the `ramp` deck (`listLength(getDeckCards("ramp"))`), not `lastActionResult`, so a
  pass, a timeout and a forced random lead all resolve the same way.

**Set value without a sort selector.** Every card carries `pow = 10^digit`. For two sets of equal size, the sum
of `pow` orders exactly like the rulebook's "digits read in descending order" number (digits are 1–9 and a set
never exceeds 9 cards, so no carry can cross a digit position); a set one card larger always wins, which the
count test grants by itself. `check_odometer.py` brute-forces this for every pair of multisets up to size 4 and
100k random pairs of sizes 5–9. The **displayed** value is the real number: after `sortDeck ramp rank desc`,
`listToString(getObjectFieldList(getDeckCards(ramp), "rank"), readable false, delimiter "")` → `"82"`, shown in
the table's deck label and in the follow prompt ("Bob, beat 82: play 2 or 3 cards …").

**Taking one card = the player's choice** (the original lets you choose). The table set sits one card per slot
in the widget's top row (`set_0..set_5`, dims `[2, 6]`); the beater's play is spread into the bottom row
(`new_0..new_5`, labelled "Bob plays 82"); then `selectCentralWidgetDeck` over the occupied top-row slots
(`sublist(setSlots, 0, min(oldCount, 6))`, 20 s, `defaultSelect set_0`) → `dealDeck` that slot (qnt 1) to the
player. A single beaten card is taken automatically; a player who just went out takes nothing. Then the top row
is scrapped and the bottom row moves up slot by slot. A set of 7+ cards stacks its overflow in the last slot
(only a same-colour set can exceed 6; picking that slot takes its top card).

**Passing does not knock you out** — the official rules say "if you pass this turn, you can play as normal on
your next turn", so the wave-3 spec's "pass = out of the trick" is not what I built. The round ends when the
pass streak reaches `numPlayers − 1` (everyone else passed in turn after the last play); the last player leads
the next round with one card. No one can "go out" mid-hand without ending the hand, so the streak threshold
never needs Emperor's active-list adjustment.

**Other rulings, as the rulebook says them:** 9 cards each at every player count (the spec's "2p deal 12?" —
the rulebook deals 9 to everyone; I kept 9). The leader of hand N+1 is the seat to the left of hand N's first
player (`nextPlayer(players, handLeader)`); within a hand, the last player to play leads each new round. 15
points does not end the game — like Pickle's 21, it only adds "<name> reached 15+ points — the classic game
ends now. Host, your call!" to the hand-result card; rounds continue until the host says I'M SO DONE and
`getPlayersWithMinScore` wins.

## What a hand does (one gameLoop iteration)

1. **Hand setup** — `roundNumber`, `current = lastPlayer = handLeader`, table state reset; `shuffleDeck garage`;
   `dealDeck` 9 to everyone (`weight asc` = sorted by digit, then colour); `showAllPlayersHands`; `startClip`;
   `createGenericCardWidget [2,6]` on the 12 slot decks; `set_0` labelled "Bob leads - play one card"; 6-s
   "Hand N: Bob leads" card.
2. **Turn loop** (`[]`, 14 groups): *Turn prep* (`isLeading`, `handSize`, `nxt`, highlight, "Bob to play"
   label) → *Lead* / *Follow* (one runs) → *After the play* (`playedCount`, `wasPass`, `wentOut`, `oldCount`)
   → *A pass* (streak++) → *A play stands* (`sortDeck`, `newPow`/`newValue`, spread into the bottom row, label)
   → *Take one card - choose* / *- the only one* → *The play becomes the table* (scrap the top row, move the
   bottom row up, labels, `tableCount/Pow/Value`, `lastPlayer`, streak = 0) → *Out of cards* (`handOver`) →
   *Round status* (`roundOver`) → *Everyone passed* (clap + `animateBox` on the last player, clear the table,
   `current = lastPlayer`) → *Next player* → *Hand finished?* (`isActionLoop = NOT handOver`).
3. **Score the hand** (repeat per player: delta = cards left, secondScore = cards left, reveal line) →
   **Announce the hand** ("Bob emptied their hand!" + every player's `+N`, 8 s, + the 15-point line when due).
4. **Play again vote** (Emeralds host vote, widget hidden) → **Reset scores** → **End round** (secondScore → 0
   unconditionally, `recallCards players → garage`, every table deck → garage, `removeWidget`, `endClip`,
   `roundIndex++`, `handLeader` rotates, `currentMaxScore`; `checkWinCondition` here) → **Change players**
   (both spectator flags; `players`/`numPlayers` recomputed, `handLeader` falls back to `players.0`).

## Standard kit / hoisting

- Welcome notification with the host `formatString`; tutorial `createMixVote` in the validator-approved hoisted
  form (Pickle/Expired/Ballpark), `"Everybody!"` literal in its svc; "Tutorial" group of 4 learner cards (deck
  and goal; beating the table with the 942 banner; take one / pass / lead; ending a hand) ending in
  `tutorial:false`.
- Play-again vote + postGame winner notification from Emeralds (hoisted targets/options; `I'M SO DONE` /
  `Reset scores` literals kept in svc). Winner header uses `getPlayersWithMinScore` ("wins with the fewest
  points" / "share the win …"). `showScore` ×2 in `beforeLoopActions`, both `order: "lowest"`; secondScore
  format `+($1)` = this hand's points.
- `strings.Default`: 40 keys — every header/text/prompt/label format, `bannerImg` / `wallpaperImg`, vote
  targets + options, post-game copy. **Two player-facing strings are NOT hoisted: the two `preHandler.error`
  messages.** The preHandler is not a payload and the preset/cached merge is unproven there, so they are
  literal exactly as Emperor ships them. `visualSettings` dashboard palette `#f7f3e8 / #22262e / #d9772a` +
  `increaseHandHeight` + wood `cardHandBackgroundImage`; no per-action colours anywhere.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers, `setRole`,
  score ← **`currentMaxScore`**, both `showScore`s, `changeLayout`); `turnPlayerToSpectatorActions`
  (`recallCards oldPlayer → garage`, lists, `changeLayout`). Transitions fire only at the trailing group, i.e.
  between hands, so a joiner is simply dealt in next hand and the `players` list is stable within a hand.

## Deviations / things I could not verify without a call

New in this build:

1. **The preHandler contract itself** — Emperor is the only game that uses it and Emperor has not been
   play-tested. Watch: does an illegal selection re-prompt (with the error shown) or stall the turn; does the
   selection survive a rejection or get cleared.
2. **`minCards: 0` + a Confirm with nothing selected = pass, with a preHandler attached.** Fugitive (prod) proves
   `minCards: 0`; combining it with a preHandler is new. If the engine never calls the preHandler on an empty
   confirm, nothing changes (the ramp is empty → pass). If the engine refuses an empty confirm outright, passing
   is only possible by letting the 40-s timer run out — playable but slow; the fix would be Emperor's Pass card.
3. **Follow timeout = pass** — no postHandler on the follow action, on purpose (`playOneRandomCard` would play an
   illegal card whenever the table holds more than one card). Assumes a timed-out `playCards` ends with nothing
   played.
4. `fetchCardsField(inputCards, "pow"/"suit"/"rank")`, `unique`, `sumAllElementsList` on those lists — the
   preHandler note names `fetchCardsField` as the workhorse; the other two are documented basic selectors.
5. **`sortDeck` with `order: "desc"`** (documented; prod games only use `asc`), and `getDeckCards` returning
   cards in sorted order afterwards (Pecking Order relies on this), so the spread lands 8 then 2 and
   `listToString(…, delimiter "")` reads "82". If `desc` is ignored the value string reads "28" — display only;
   legality uses `pow` and is unaffected.
6. `moveCards` with `qnt: 1` from a sorted deck taking the TOP card (so slots fill in descending order), and
   `moveCards` with a **list** `from` where some decks are empty being a no-op (Emperor and Pickle both rely on
   empty-source moves being harmless; the single-deck moves here carry explicit skips).
7. `selectCentralWidgetDeck` result read as `getCachedObjectValue(lastActionResult, <current>)` with
   `defaultSelect` (Expired/Shark pattern, unverified in wave 1), and `dealDeck` with a **cached** deck name.
8. A card dealt mid-hand is probably appended to the hand rather than re-sorted into digit order — cosmetic.
9. Deck labels on **empty** slot decks ("Bob leads - play one card", "Bob to play") — Pickle labels empty trick
   decks the same way. Widget `[2, 6]` is untested for size; `[2, 5]` (overflow at 6) is the fallback.
10. `playable: "allAvailable"` with no `playableInclude` — deliberately: every card can be part of some legal set
    (a low card joins a bigger same-colour set), so no honest per-card prefilter exists; the preHandler is the
    enforcement, and the prompt states the count and value to beat.

Inherited from Pickle (still unverified there):

11. Joiners start on the current MAX score (penalty game).
12. Cached `duration` / `notification` / `label` on `playCards`, `createNotification`, `setDeckLabel` — the
    universal preset/cached/computed merge.
13. `getObjectFieldList` on card objects from `getDeckCards` / `playerHand` exposing custom fields (`pow`, `rank`).
14. `sublist` with a computed `end`, `minValue` on a two-element list, `nextPlayer` for seat rotation.
15. `checkWinCondition` on End round rather than on the vote group; `testData` on the staging setup (from the
    Pickle copy) left untouched.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), hand-start card (6 s), one hand-result card
  (8 s); turns and round ends use highlights, deck labels, clap + `animateBox` — no per-turn pop-ups.
- feedback_animatebox_empty_list → ✓ `animateBox` always has exactly `lastPlayer` (set at every play; a round
  cannot end before a play).
- feedback_showscore_usage → ✓ once (+ secondScore) in beforeLoop; re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ enforced by the preHandler on both `playCards` (item 10 for why not
  `playableInclude`).
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMinScore` (lowest wins).
- feedback_default_team_colors / feedback_game_naming → N-A single team / ✓ own name, copy and art; no source
  names anywhere in the JSONs (grepped).
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ `startClip` per hand, `endClip` in End round.
- feedback_card_game_required_setup → ✓ slot decks `public`, `changeLayout HIGHLIGHT/VERTICAL 45`,
  `setImagesRow` transparent 230 + `increaseHandHeight`, `showAllPlayersHands` after the deal.
- feedback_card_widget_defaults → ✓ wood texture on widget and hand.
- feedback_create_deck_and_roles → ✓ `createDeck name: odometer_cards, set: all, customName: garage`; scratch
  decks are `createCustomDeck`; roles list with the default player role.
- feedback_card_sets_format / feedback_card_json_required_fields → ✓ `sets.all = {name: 1}`; name/label/image
  on every card; validator 0/0.
- feedback_getcardfield_vs_getobjectfield → ✓ no `getCardField` at all; `getObjectFieldList` on deck/hand
  objects, `fetchCardsField` on `inputCards`.
- feedback_posthandlers_and_duration → ✓ `playOneRandomCard` only on the timed lead; follow and pick default to
  pass / slot 0 by design (items 3, 7); `allConnectedUsers` duration on all three; host vote Emeralds verbatim.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score (max, item 11), role, lists, layout; no one-off cards (hands
  are per hand); `handLeader` falls back if the leader leaves.
- feedback_no_parallel_for_action_loops → ✓ bare `[]` turn loop with `isActionLoop` in the last group.
- feedback_parallel_block_patterns → N-A no parallel blocks.
- feedback_voteresult_shape → ✓ no `voteResult.0` scalar reads outside the verbatim kit.
- ludio-prehandler → ✓ explicit `listLength(inputCards) >= 1` on the lead; every clause empty-safe; error +
  success only; `inputCards` never used outside the preHandler.
- describe: five keys, "Odometer Overview", `2-6` both fields, `5 mins/round` = `timePerRound`, fixed section
  names, `icon.png`, no `<b>`, square banner, tags from the live set → ✓.

## How to play-test it (Ankit)

1. ptr → New call → "Odometer" → 3+ players → Start. Expect the cream welcome with the 9-4-2 banner, the host's
   tutorial mixVote, then "Hand 1: <host> leads", a sorted 9-card hand on the wood strip, an empty 2×6 table
   whose first slot reads "<name> leads - play one card". Cameras show `0` and `+0`.
2. Leader: select TWO cards and confirm → the error "Lead with exactly ONE card…" should appear and the turn
   should still be open (item 1). Play one card: it lands in the bottom row as "<name> plays 7", then moves to
   the top row labelled "<name>: 7".
3. Next player: confirm with nothing selected → should count as a pass and move on (item 2). Then a player beats
   the 7 with a single 8: prompt read "beat 7: play 1 or 2 cards…"; the 7 is taken into their hand
   automatically (one beaten card = no choice). Then beat the 8 with two same-colour cards (e.g. 2+9 → shown as
   "92", item 5): the beater must be asked to click one card of the beaten set — with a single 8 that is again
   automatic, so first build a two-card table, then beat it with two or three and check the click-to-take.
4. Try the illegal follows: same value ("82" on "82"), lower value, mixed colours-and-numbers, too many cards
   (three on a single). Each should bounce with the follow error. Let the 40-s timer expire once — it should
   count as a pass (item 3).
5. Let everyone pass after a play: clap + winner animation on the last player, the table clears, and that player
   leads the next round with one card. Then have a player go out: "<name> emptied their hand!" with every
   player's `+N`, totals rise by cards-left and the small score shows `+N`; when someone reaches 15+ the extra
   "Host, your call!" line appears. The host vote appears with the widget hidden; "Keep scores" → hand 2 led by
   the seat left of hand 1's leader; "Reset scores" zeroes everyone.
6. "I'M SO DONE" → "<name> wins with the fewest points!" (or "share the win…"). Between hands have a spectator
   join: they should arrive on the HIGHEST current score (item 11) and get 9 cards next hand; a leaver's cards go
   back to the deck. Also try a leader holding a hand that is all one colour: playing all of it should end the
   hand at once.
