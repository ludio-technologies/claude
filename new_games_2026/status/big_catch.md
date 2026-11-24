# Big Catch — build status (2026-09-20)

Retheme of Coyote (HeidelBÄR 2020 rules). 3–8 players, 3 mins/round, tags `social deduction, filler, push your luck`.
Fishing fleet: every captain's catch card is chalked on their hull for the whole fleet to read — except their own.
Bid on the fleet's total (every hull plus one hidden hold card) or call "Too high!"; the loser of the challenge loses
a life; 3 lives each; the last captain afloat scores +1. Built from `scripts/turing_test/gen_turing_test.py` (DSL,
kit hoisting, smart-parallel private briefings) and `scripts/expired/gen_expired.py` (imported deck, face-down
videobox decks, `[]` turn loop, private card notifications), with the standard kit from
`new_games_2026/templates/{enigma,emeralds}.json`.

## Where it is

| | |
|---|---|
| Staging setup | `5404f900-63ff-4b5f-b94c-1df7e4735b29` on https://ptr.ludio.gg — name now **Big Catch** (was "Big Catch (WIP)", a Turing Test copy), type FULL |
| Deck | **`33365c62-bb83-4319-a406-ee7054ec5b01`**, `script.name` = `big_catch_cards`, 29 cards — `GET /api/deck` had no such row, so it was **POSTed once** (201); future updates must `PATCH /api/deck/33365c62-…`, never POST again. Read-back equals the local file |
| Game JSON | `game_jsons/big_catch.json` — **0 errors / 0 warnings** (template baseline turing_test.json: 0 / 0) |
| Cards JSON | `game_jsons/big_catch_cards.json` — 0 errors |
| Describe JSON | `game_jsons/big_catch_describe.json` — 0 errors; url **`dist_cards`** (createDeck / createVideoboxDecks / moveCards / flipOverTopCard) |
| Generators | `scripts/big_catch/gen_big_catch_assets.py` (Pillow art + Cloudinary, sha1-verified, contact sheet in `bc_art/`), `gen_big_catch_cards.py`, `gen_big_catch.py` (kit + game JSON), `check_big_catch.py` (orphan strings / literal copy / alias checks), `push_staging.py` (snapshot → deck POST-or-PATCH → PATCH raw → PATCH describe → re-GET diff; `--verify` for diff only; snapshot in `scripts/big_catch/staging_snapshots/`) |
| Push | deck POST 201, PATCH raw 200, PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal, one deck row |
| Content bank | none needed (brief) |

Assets (Cloudinary `images/zee_games/big_catch/`, Pillow, flat colour, no third-party art; every URL version-less and
sha1-verified against both the versioned and version-less URL; contact sheet checked by eye):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/big_catch/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/big_catch/wallpaper.jpg
- cardback 600×960 — `.../big_catch/cardback.png`
- 13 faces 600×960 — `.../big_catch/c_m10.png`, `c_m5`, `c_0`, `c_1`, `c_2`, `c_3`, `c_4`, `c_5`, `c_10`, `c_15`, `c_20`, `c_q` (Mystery Crate), `c_max0` (The One That Got Away)

Play: `https://ptr.ludio.gg/?setup=5404f900-63ff-4b5f-b94c-1df7e4735b29` (not opened by me — no live test, per brief).

## The crux: "everyone sees your card but you" — which approach and why

**Private notifications + private prompts, not label inspectors.** I could not cite a shipped game that sets
`labelInspectors` on a *videobox* deck: every `inspectLabel`/`setLabelInspectors` use in `game_jsons/` (Enigma prod,
Concealment, Party Crasher, Turing Test, Super Dark, Palette, Cops and Robbers) is on a **widget custom deck**, and no
game labels a `videobox_<id>` deck at all. So, per the brief's default:

1. Each captain's card is dealt **face-down into their videobox deck** (`moveCards` with `facedown` + `cardNames`,
   Expired's pattern) — everyone sees a card back on every camera, nobody sees a face until the reveal.
2. At the start of every round a **smart-parallel private `createNotification`** tells each living captain "Chalked on
   the other boats: Bob: 15, Carol: -5 and Dan: ?" **and shows those cards as `images`** (one image alias per card
   name). The text/image lists are precomputed per player in a `repeat` group (`listByDictionary` over `alive − [p]`),
   so the parallel block writes nothing to the cache.
3. The same "You can see: …" line is repeated inside the captain's own **`private: true` Raise/Call vote and bid
   input**, so nobody has to memorise anything. Enigma (prod) proves a private `createInput` hides its question from
   non-actors; Royal/Hungarian Mafia (prod) prove private `createVote`s. Nothing in the game shows a player their own
   card until the flip.

Caveat inherited from the engine: spectators receive every notification, so a spectator sees every card.

## What a round does (one gameLoop iteration = one bidding round; a "voyage" = until one captain is left)

1. **Voyage start** (skip unless `newVoyage`) — `voyage++`, `lives = {p: 3}`, `peeks = {p: 2}` (Coyote: 3 Peek cards,
   2 open eyes), lives shown as **secondScore** ("3 lives"), `startClip`, 6-s "Voyage N sets sail" card, starter =
   `starterIdx`.
2. **Round start** — `alive = players ∩ keys(lives > 0)` (seating order, drops leavers), `voyageOver = numAlive ≤ 1`,
   bid state reset, `shuffleDeck sea`.
3. **Deal** (repeat numPlayers, living captains only) — read the top card of `sea`, record name/label/value/type and
   the "Name: label" line per player, `moveCards sea → videobox_<p>` face-down by name. **Hold** — one more card to
   the off-board `hold` deck (unknown to everyone). **Prepare views** + **Cards on the water** (above).
4. **Bidding loop** (`[]`, `isActionLoop`): `cur = players[turnIdx]`, skipped if dead.
   - Opening bid: no vote, straight to the input. Otherwise a private `createVote` **Raise / Too high! / Peek at the
     hold** (Peek only offered when the captain has a peek left; 25 s, 1 s if disconnected, `oneClick`); no answer =
     **Too high!**.
   - **Peek**: `peeks[cur]−1`, private 6-s card with the hold card's image and label, then the captain must raise.
   - **Raise**: private `createInput type:number` (30 s, sentinel `-999`); `round()` the value; a bid that does not
     beat the current one (or no answer) becomes **current bid + 1**; 3-s "X bids N" card to all. At **bid ≥ 150** the
     next captain is forced to call (loop guard).
   - **Call**: 3-s "X calls: Too high!" card; loop exits.
5. **Flip the hulls** — `flipOverTopCard` on every living captain's videobox (0.4-s ripple). **Resolve** — values via
   `listByDictionary(alive, cardValOf)`; **Mystery Crate** (`?`) → the next `sea` card is drawn (moved to `hold`) and
   counts instead; **The One That Got Away** (`x0`, also if the replacement is it) → subtract `max(highest card, 0)`;
   `total < bid` → bidder loses, else caller loses. Loser: `lives−1`, `peeks = min(peeks, lives)` (discards a closed
   eye first, like the original); winner: `peeks = min(peeks+1, lives)` (re-opens a closed eye). Loser's secondScore
   updated, loser highlighted red, 12-s reveal card to all with **every card in play as images** and the arithmetic
   ("Total catch 23 — Bob overbid!" / "… Carol called it wrong!", hold card, crate draw, got-away line, "X loses a
   life — and is out of the voyage!").
6. **Recall the hulls** → `sea`, hold → `sea`; `alive`/`numAlive` recomputed; the **loser opens the next round**
   (a dead loser is skipped, so play passes left — original rule). `voyageOver = numAlive ≤ 1`.
7. **Voyage end** (skip unless `voyageOver`) — the last captain +1 (main score), winner animation + clap, 8-s card,
   `endClip`, `newVoyage = true`, next starter = left of the loser. **End game?** (skip unless `voyageOver`) —
   Emeralds host vote → **Reset scores** → **Next round** (`currentMinScore`, `checkWinCondition`) → **Change
   players** (both spectator flags, empty).

## Deviations from the brief / spec, and decisions to look at

1. **Peeking and the hidden hold card are implemented** (the brief's per-game spec only listed the specials and
   lives; the top-level ask was "specials and the lives rule per the original", and in Coyote the lives ARE the Peek
   cards). Model: `lives` + `peeks ≤ lives`. Peek costs a peek, not a life; winning a challenge earns one back; losing
   a life only costs a peek when peeks == lives. The start player cannot peek on the opening bid (original rule) —
   implemented as "no peek while there is no bid". If you want the plainer game, delete the `peek` group and the
   `raiseCallPeekTargets` branch in `gen_big_catch.py` (the vote then always has two options).
2. **No central widget.** Cards live in videobox decks, the draw pile (`sea`) and the hold are off-board custom decks,
   and the layout is `ANNULUS` (Ballpark / Water Fight). This keeps every `createVote`/`createInput` free of the
   widget-squish warning and keeps the reveal on the cameras. The hold card is therefore only ever *seen* through
   notifications (the peek card, and the reveal card's image list).
3. **Round vs voyage.** `gameLoop` iteration = one bidding round (`timePerRound: 3` / "3 mins/round"); the play-again
   host vote fires only when a voyage ends (one captain left), like Expired's game-point gate. With 8 players × 3
   lives a voyage is ≥ 21 rounds — that is the original's length, but `LIVES` in `gen_big_catch.py` is the knob
   (2 makes a voyage roughly a third shorter).
4. **AFK/disconnect policy:** no Raise/Call answer = call; no bid typed = minimum raise; disconnected captains get 1-s
   timers, so a dropped player auto-calls every time their turn comes and bleeds out of the voyage quickly.
5. **Bid cap 150** forces a call so the loop always terminates (the theoretical maximum total is well under 100).
6. **Spectator joining mid-voyage** gets 1 life / 0 peeks (plays the next round); a new voyage resets everyone to 3.
   A leaver simply drops out of `alive` at the next round start; if that leaves ≤ 1 captain the voyage ends there.
7. **"x0" with no positive card in play** does nothing (subtracts `max(max, 0)` = 0) — the brief's "highest positive
   card counts 0" reading, not the literal "highest number card becomes 0" which would *raise* an all-negative total.
8. Copy calls the eyes "peeks", the Peek cards "lives", the centre card "the hold", and the round loser's card
   "chalked on the hull". The deck is the brief's 29-card list (Coyote's own is 17).
9. `testData` on the staging setup still carries Turing Test's role settings; the describe PATCH replaced
   name/banner/description/rules/tags/url.
10. No memory note written (deliverables are the files above); the parent can fold this in.

## Unverified engine assumptions (no play-test; inherited wave-1/2 ones re-listed)

- **`createInput type:number` result**: read via `getCachedObjectValue(lastActionResult, cur, default -999)` and
  normalised with `round()` — assumes `round` coerces a numeric string if the value arrives as one (Ballpark compares
  the raw value directly; neither is play-tested). If bids compare wrongly, swap `round` for `stringToInt(toString(x))`.
- **`createVote` for one actor with `private: true`, cached `targets` (2 or 3 strings), `oneClick`, `get_all_votes`
  + `duration`**: `lastActionResult.voteResult` is `[chosen]`, empty on timeout (fallback appended).
- **`createNotification.images` as a computed/cached list of image aliases** (card names) — the field is documented;
  Expired uses a preset list. **`cached.image: "holdName"`** resolving a cache value as an alias (Pitfall postGame
  pattern).
- **Smart-parallel private notification** with computed `to`/`text`/`images` from index-keyed dicts and a per-action
  `skipCondition` on `spaIndex` (Turing Test briefings; per-action skips inside smart blocks: Rainbow Blackjack prod).
- **`moveCards` deck → `videobox_<id>` with `facedown` + `cardNames`, `flipOverTopCard` on a videobox deck, and
  `createVideoboxDecks facedown + cardback`** (Expired / Not My Problem).
- `listByDictionary(list, dict)` mapping player ids → strings/numbers (trivia + Cops and Robbers prod),
  `getObjectKeysWithPositiveValue(lives)` (Knockout prod), `intersect(players, keys)` keeping `players` order,
  `createDict(players, createItemList(n, 3))`, `sumAllElementsList` / `maxValue` / `minValue` on number lists,
  `listToString(readable: true)` producing "A, B and C".
- `setCachedObjectFieldValue` writes are never wrapped in `ifElse` (eager evaluation) — dead captains are skipped
  with per-action `skipCondition`s instead.
- `showScore` secondScore `format` passed as a cached strings key (Expired).
- `equals(choice, cached "raiseCallTargets.0")` — dotted cached ref into a strings list, string compare.
- `getDeckCards("sea")[0]` is the card `moveCards qnt:1` would take — irrelevant in practice because every move
  names the card (`cardNames`).

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format hoisted
  (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours dropped; 5 learner cards
  (banner, two number cards, -5, the two specials, winner) + `tutorial:false`. Welcome uses the host `formatString`
  (`fmtTeachMoment`), duration 8.
- Play-again: Emeralds vote with `playAgainTitle` / `playAgainQuestion` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; `playAgain`/`reset` saveValueInCache left literal (parity). Fires only at voyage end.
- PostGame: Emeralds winner notification with `fmtWinnerLine` + `winsWord`/`shareWinWord`; `endClip`.
  `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` (score + lives) in `beforeLoopActions`.
- 56 strings keys, no orphans (`check_big_catch.py`), incl. `bannerImg`/`wallpaperImg`, both vote target lists +
  options (`raiseCallTargets`, `raiseCallPeekTargets`, `raiseCallOptions`), every notification/vote/input copy,
  the lives format and the post-game copy. No strings key is ever written. Vote-result comparisons reference
  `raiseCallTargets.0/.1` and `raiseCallPeekTargets.2`. `visualSettings` = deep sea `#0C3652` / cream `#F8F1E1` /
  brass `#DEAA48`; zero per-action colours. One role (`player`, "Captain"), team `all`.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`,
  `setRole player`, `lives[new]=1`, `peeks[new]=0`, score ← `currentMinScore`, secondScore 1, both `showScore`s,
  `createVideoboxDecks` rebuilt, `changeLayout ANNULUS`); `turnPlayerToSpectatorActions` (players/numPlayers,
  `createVideoboxDecks`, `changeLayout`); flags on the trailing empty "Change players" group, which runs after every
  card has been recalled. `turnIdx` is re-modded at round start so a shrunken roster cannot index out of range.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), voyage card, one private "cards on the
  water" card per round, 3-s bid/call lines (they ARE the shared state — there is no board), one reveal card, voyage
  winner, post-game winner. Lives live on the cameras.
- feedback_animatebox_empty_list → ✓ the only animateBox (voyage winner) is skipped when `numAlive == 0`.
- feedback_showscore_usage → ✓ score + lives set once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards / hands.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single team.
- feedback_game_naming → ✓ rethemed to Big Catch; own copy, own art, the brief's deck.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per voyage, `endClip` at voyage end and postGame.
- feedback_card_game_required_setup → ✓ imported deck via `createDeck` + `customName`, scratch decks via `createCustomDeck`, `changeLayout`, standard avatar; no hands → no image row / showAllPlayersHands.
- feedback_card_widget_defaults → N-A no widget.
- feedback_getcardfield_vs_getobjectfield → ✓ only `getObjectField` on `getDeckCards(...)` objects.
- feedback_card_json_required_fields / card_sets_format → ✓ validator-clean; unique card names; `sets.all` is a dict.
- feedback_cards_vs_votes → ✓ two/three-option choice = vote; free number = input; nothing needs a card grid.
- feedback_widget_hide_around_votes → N-A no widget (no squish warnings).
- feedback_voteresult_shape → ✓ `voteResult` saved as a list and unwrapped with `selectElement(append(...), 0)`.
- feedback_no_parallel_for_action_loops → ✓ bare `[]` loop with `isActionLoop` set in "Advance".
- feedback_parallel_block_patterns → ✓ one smart-parallel block (Cards on the water) reads precomputed dicts and writes nothing; no stage-level skip on it, per-action skips only; no dependent blocks.
- feedback_posthandlers_and_duration → ✓ no postHandlers; single-actor vote/input use the `allConnectedUsers` ifElse duration.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only, at voyage end.
- feedback_spectator_to_player_checklist → ✓ score, lives/peeks, role, lists, videobox decks, layout; no hands/one-off cards.
- describe: five keys, "Big Catch Overview", `3-8` both fields, `3 mins/round` = `timePerRound 3`, fixed section names, `icon.png`, no `<b>`, tags from the live set, url `dist_cards` → ✓.
- staging upload → ✓ open API PATCH, round-trip verified byte-for-byte; deck POSTed once after a `GET /api/deck` check; never touched try.ludio.gg.

## How to play-test it (Ankit)

1. ptr → New call → "Big Catch" → 3+ players (bots fine) → Start. Expect the sea/brass welcome with the boats banner,
   the host's Everybody!/Nobody! tutorial mixVote (5 cards, no replay in round 2), then cameras in a ring with
   "3 lives" under every score and a card back on every camera.
2. Round 1: every player gets ONE private 9-s card "Round 1: the nets are in" listing and showing the OTHER players'
   cards — **check from two seats that you never see your own card**, and that a 3-player table shows 2 cards each.
3. The starter (brass highlight) gets the private bid box straight away; type a number and everyone sees "X bids N"
   for 3 s. The next captain gets the private Raise / Too high! / Peek at the hold vote whose question repeats
   "You can see: …" — **confirm the other players see neither that question nor the input**. Type a bid lower than
   the current one: it must become current + 1.
4. Peek: pick "Peek at the hold" — a 6-s private card shows the hold card, then the bid box opens (must raise). Peek
   again next turn: the option should be gone once peeks are spent (start with 2); after winning a challenge one comes
   back.
5. Call "Too high!": every living camera's card flips, the loser turns red, and the 12-s reveal card shows all cards
   in play plus the hold (and the Mystery Crate's replacement / the got-away line when those specials are out) with
   the total; the loser's "N lives" drops by one and they open the next round. Let a player reach 0: they must sit out
   (no card, no turn) with "0 lives".
6. Play down to one captain: winner animation + "X is the last captain afloat!", +1 on the main score, then the host's
   Reset / Keep / I'M SO DONE vote. Keep → voyage 2 resets everyone to 3 lives; DONE → winner / share-the-win banner.
   Between voyages, have a spectator join (arrives with 1 life, lowest score, a card back on their camera) and a
   player leave (the ring shrinks, bidding skips them).
