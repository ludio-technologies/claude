# Oxygen — build status (2026-09-19)

Retheme of Deep Sea Adventure. 2–6 players, ~20 min. Push-your-luck: rival astronauts share one station and one oxygen tank (25); a tether of 32 hidden-value samples in 4 tiers; three spacewalks; most banked points wins.

## Where it is

| thing | value |
|---|---|
| staging setup | `ddab5fae-b201-4e86-8a70-e822b0198518` on `https://ptr.ludio.gg` (name **Oxygen**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `bdaca19e-1add-481a-a095-56d268d2a514`, `script.name` = `oxygen_cards` (`GET /api/deck` had no row → POSTed once, 201; future updates must PATCH this id) |
| game JSON | `game_jsons/oxygen.json` — **0 errors / 0 warnings** (template baseline `game_jsons/expired.json`: 0 / 0) |
| describe | `game_jsons/oxygen_describe.json` — 0 errors; tags `push your luck`, `strategic`, `filler`; url `dist_cards`; Duration "20 mins" = `time: 20` |
| cards | `game_jsons/oxygen_cards.json` — 40 cards (32 samples + 8 control cards), one set `all`, 0 errors |
| generators | `scripts/oxygen/gen_oxygen_images.py` (Pillow art + Cloudinary upload, `--verify` sha1-checks live URLs), `gen_oxygen_cards.py`, `gen_oxygen.py` (game JSON), `push_staging.py` (deck GET→POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only) |
| assets | Cloudinary `images/zee_games/oxygen/` — `banner.png` (1080², no text), `wallpaper.png` (1600×900), `board.png` (widget background), `blank.png` (empty cell), `t1..t4.png` (hidden tier faces), `v0..v15.png` (value faces), `station/oxygen/dive.png` (info cards), `btn_dive/btn_back/btn_take/btn_leave/btn_drop.png` (button cards). All 32 version-less URLs sha1-verified against local bytes. Map in `scripts/oxygen/oxygen_images.json`. |

Play: `https://ptr.ludio.gg/?setup=ddab5fae-b201-4e86-8a70-e822b0198518` (not opened by me — no live test, per brief).

## Board model — and why divers are highlights, not pawn cards

Central widget `[5,8]`, `ratio "1"` (square cells), background `board`:

- **Row 0 = control row**: `station` (label "Safe: <names back aboard>"), `oxygen` (label "Oxygen: N"), `dive` (label "Walk N of 3"), then five **clickable button decks** `btn_dive`, `btn_back`, `btn_take`, `btn_leave`, `btn_drop`. Every control deck holds one face-up card from the deck (its art is the button), so `selectCentralWidgetDeck` always clicks a card-holding deck — the proven case — instead of an `emptyImage`-only deck.
- **Rows 1–4 = the tether**: `cell_1..cell_32`, created in the first gameLoop group with `repeat 32` (Dodgeball pattern: `counter: true, counterIncludesTopCard: false`, `emptyImage` = blank cell art). Samples sit in cells **face-up**: the card face shows only the tier shape/colour and "?"; the value lives in card fields (`points`/`rank`) and a `face` field (URL of the value art) that is only shown at banking. This is deliberate: a face-down card would show the *deck's* cardback, which is fixed per cell, and samples move between cells when the track compacts — so the tier could not travel with the card if it lived on a cardback.
- **Divers = cached positions + `highlightDecks` + deck labels.** `pos` is a `{player: cellIndex}` dict (0 = station); each turn the mover's old cell loses its highlight and label, the new cell gets a border in the player's colour (`highlightDecks`, several concurrent colours are proven in Enigma) and the label "Name ↓"/"Name ↑" (direction). The same colour is put on the player's camera (`highlightPlayers`) at every spacewalk start, so the legend is the camera grid.
  - Why not pawn cards: a pawn card would share a cell deck with the sample card, and which card a deck *displays* when two are stacked depends on `moveCards` ordering (`reverseOrder` exists, so default append is the far end) — unverified either way, and a wrong guess hides the sample or the pawn. Putting pawns in a second row of 32 slot decks would need an 8×8 widget of tiny cards. Highlights keep the grid at 5×8, keep every cell holding *only* samples (so "take the sample here" is a plain `moveCards cell → videobox` with no `cardNames` and sunk stacks travel intact), and occupancy for the skip-over rule is a pure cache computation anyway.
- **Carried samples** = the player's face-up **videobox deck** with counter (public tier + count, hidden value — exactly the original's "shape visible, value hidden"). **Banked** samples go to an off-board `bank` deck; the score display is the banked total.

## What was built

**Deck** (`oxygen_cards`, set `all`): `s_<v>_a`/`s_<v>_b` for v = 0..15 (fields `points`, `rank` = v, `weight` = tier 1–4, `type` = `t1..t4`, `image` = tier art, `face` = value art URL) + 8 control cards. Unique names throughout.

**Game flow** (one gameLoop iteration = one spacewalk):
1. *First iteration only*: Tutorial → Create track cells (repeat 32) → Setup board (`changeLayout VERTICAL 50%`, widget, `startClip`).
2. *When `dive == 1`* (first game and every play-again): Gather samples (repeat 32: every cell → `pool`, skipped when empty), bank → pool, `pool → tier_k` by `cardType`, shuffle each tier, Lay out (repeat 32: `tier_(i//8+1) → cell_(i+1)`, qnt 1), `trackLen = 32`.
3. *Spacewalk start*: rebuild `pos`/`dir`/`colorOf` dicts from the current `players` (so roster changes at the loop boundary are absorbed), oxygen 25, `safe = []`, labels reset, camera colours re-applied (repeat numPlayers), 5-s "Spacewalk N of 3 — X goes first" card.
4. *Turn loop* (`[]` nested loop, 11 groups): Turn setup → **Breathe** (oxygen −= carried; `lastTurn` when ≤ 0, alarm card) → **Choose direction** (SCWD `btn_dive`/`btn_back`, only if carrying, not yet turned, and off the station; 20 s, default = turn back) → **Roll** (`d1`,`d2` = `randomElement([1,1,2,2,3,3])`, `steps = max(d1+d2−carried, 0)`, `occ = getObjectValues(pos)`) → **Move one step** (`repeat steps`: candidate = pos+dir, then a 5-deep `contains(occ, …)` cascade skips occupied cells — 5 = max number of other divers; clamp: past the last cell → stay, ≤ 0 → station) → **Land** (write `pos`, mark `safe` on arriving home, move highlight + label, station label, 3-s roll card to all: "X rolls 2 + 3 — carrying 1: moves 4 outward. Spot 7: a Tier 2 sample.") → **Take?** (SCWD `btn_take`/`btn_leave`, 15 s, default leave; skipped on an empty spot or on the last turn) → **Take** (`moveCards cell → videobox`, private 5-s card with the tier art, the tier's point range and the new load) → **Drop?** (only on an empty spot while carrying; SCWD `btn_drop`/`btn_leave`, 12 s, default leave) → **Drop** (`sortDeck` the pile by points asc, move the index-0 card by name to the cell, 3-s card to all) → **Advance** (loop ends on `lastTurn`, everyone safe, or the safety cap).
5. *Spacewalk over*: 4-s card ("Out of oxygen!" / "Everyone is back aboard", names of who lost their load, clap or alarm). **Bank or lose** (repeat numPlayers): safe players get `updateScore delta = sum(points)` and a 5-s reveal card with their **value faces as `images`** and the values in text; their pile → `bank`; unsafe piles → `sunk`. **Close the gaps** (repeat 32: clear every cell label, move each non-empty cell down to `cell_writeIdx`, stacks move intact). **Sink lost samples** (repeat `len(sunk)`: one card at a time into `cell_(writeIdx + i//3)` → stacks of three at the far end, counter shows the stack size). `trackLen = writeIdx + stacks − 1`; `dive++`; next starter = last diver to return (original rule), else rotate.
6. After the third walk: Emeralds host vote (Reset / Keep / I'M SO DONE) with `removeWidget`/`restoreWidget`; Reset zeroes scores; `dive = 1` so the next iteration re-lays the tether; `checkWinCondition` on "End round"; empty "Change players" group with both spectator flags.

**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (validator-approved hoisted form, `"Everybody!"` literal in svc) → 5-card "Tutorial" group ending in `tutorial:false`; play-again vote and postGame winner notification via the hoisted Emeralds form (`I'M SO DONE` / `Reset scores` literals kept); `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`; `visualSettings` (`#0f2547` / `#e8f1ff` / `#4fd1e0`), zero per-action colours; 66 keys in `strings.Default` (all copy, `bannerImg`/`wallpaperImg`, vote targets + options, post-game copy, deck labels, arrows, `tierRanges` dict). No content bank (the brief says none).

**Spectators** (roster open): `turnSpectatorToPlayerActions` = `newPlayer ← waitingSpectator`, players/numPlayers via `allPlayers`, `setRole player`, score ← `currentMinScore`, `showScore`, `createVideoboxDecks` rebuilt, `changeLayout`; `turnPlayerToSpectatorActions` = players/numPlayers, videobox decks, layout. Transitions only fire at the end-of-loop group, after every pile has been banked or sunk, and the next Spacewalk start rebuilds `pos`/`dir`/`colorOf` and re-colours cameras from the new `players` list — so no per-player state is stranded.

## Deviations from the brief / original, and things I could not verify

1. **Dice use `randomElement([1,1,2,2,3,3])`, not `randomNumber`.** `randomNumber`'s `max` looks exclusive in shipped games (Nothing but Net rolls `min 1, max 13`; Groupthink uses `listLength` as `max`) but the docs in the repo do not say, and an off-by-one would give d4s. `randomElement` over the literal die faces is unambiguous and keeps the exact face distribution.
2. **Sunk stacks are placed in player order**, not "closest to the station first", and within a stack the card order is whatever `moveCards qnt 1` picks. Stacks otherwise work as in the original: `counter` shows the size, a cell's whole contents move together on take/drop/compaction, and weight/oxygen cost is per *cell*, not per card.
3. **Drop = your lowest-tier sample** (pile sorted by points asc, card at index 0 moved by name) rather than a free choice — one prompt instead of two, and the carrier only knows tiers anyway. If `sortDeck asc` puts the highest at index 0 the player drops their highest instead; the drop card names the tier either way. Flagged as unverified.
4. **Safety cap**: a walk also ends after `12 × numPlayers` turns (`maxRounds`). Without it an AFK diver carrying nothing (0 oxygen cost, never returns) could keep a walk open forever. Treated as "out of oxygen" for the divers still outside.
5. **AFK defaults**: direction → turn back (20 s, 1 s if disconnected), take → leave, drop → leave. An absent player therefore drifts home with whatever they hold rather than diving forever.
6. **Tie-break** (most high-tier samples) not implemented — ties share the win (`getPlayersWithMaxScore`).
7. **No secondScore**; carried count is already the videobox counter, banked total is the score.
8. **Reveal** is a per-player 5-s notification with the value images + text, not a physical flip on the board (samples are face-up-tier cards, see model above). One card per banking player, so up to 6 × 5 s at the end of a walk.
9. **Turn back is only offered when carrying** (original rule) and never again once taken; a diver who drops everything after turning stays homeward.
10. Widget `[5,8]` with `ratio "1"` — the doc says `ratio` is a string and Dodgeball ships `"0.77"`; square cells are new. If the row is too small, `LAYOUT_PERCENT` (50) or the ratio are one-line changes in `gen_oxygen.py`.

**Engine assumptions still unverified (wave-1 ones re-listed, per the wave-2 brief):**
- `highlightDecks` with a **computed/cached colour** and several colours live at once on widget decks; `removeHighlightDecks` on a single computed deck name (Enigma uses literal lists).
- `setDeckLabel` with a **cached** deck name and a `""` label to clear (Willpower does `label: ""` with a computed deck).
- `createCustomDeck` with `emptyImage` as a **URL** in a `repeat` (Dodgeball uses aliases, bs/duplicate use URLs, both on prod).
- `counterIncludesTopCard: false` hides the counter on single-card cells (Dodgeball relies on it).
- `createNotification.images` built from a **cached list of URLs** taken from a custom card field (`face`) — Greater Fool does it from the card `image` field.
- `getCachedObjectValue(tierRanges, hereTier)` with an **integer** key against string keys ("1".."4") — same coercion Things-to-remember describes for `set: numPlayers`.
- `moveCards` with `cardType` filter (`t1..t4`) deck → deck; `moveCards qnt 1` without `cardNames` from `sunk`; `moveCards` with no qnt moving a whole multi-card cell (a stack) into a videobox deck and back; `sortDeck sortBy: "points"` on a videobox deck.
- `repeat.qnt` from a cached number that can be 0 is never reached (the group is skipped when `steps == 0`), and `repeat` groups inside the `[]` turn loop (common: Willpower, Braggart, Rainbow Blackjack).
- `sumAllElementsList`/`getObjectFieldList` on a list padded with a preset fallback object (the fallback carries `points: 0`); `getObjectFieldList([])` → `[]` (evaluated eagerly for players with empty piles, result unused).
- `equals(clickedDeck, "btn_take")` string compare on the SCWD result (Expired/Shark pattern); `defaultSelect` on SCWD.
- `createVideoboxDecks` face-up with `counter: true` (Expired uses `facedown: true`); rebuilding them in the spectator transitions (Rainbow Blackjack precedent).
- `isAnnounceOnly` is **not** used anywhere (history-only, per the brief).

## Procedural notes

- Same environment as wave 1: Pillow only in `/usr/bin/python3`; every script written with Write and run by absolute path; `echo "-----"` not `echo =====`.
- Validator nits pre-empted: `occ` seeded as `[]` in the initial cache (the `contains()` list-arg check), and `atStation`/`wasAtStation`/`goingHome` hoisted to cache vars (the repeated-subtree check).
- The staging setup arrived as "Oxygen (WIP)" (an Expired copy); the describe PATCH renamed it to "Oxygen" and replaced banner/description/rules/tags/url.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ — welcome, tutorial, 5-s walk start, 3-s roll card (the roll is not visible anywhere else), private take card, 3-s drop card, low-oxygen alarm, walk-over card, one reveal card per banking player.
- feedback_animatebox_empty_list → N-A — no animateBox.
- feedback_showscore_usage → ✓ — once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A — no playCards.
- feedback_adapted_game_win_condition → ✓ — `getPlayersWithMaxScore` + `playAgain` gate; three walks trigger the host vote.
- feedback_default_team_colors / game_naming → N-A / ✓ (rethemed "Oxygen", own art, own copy).
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the game.
- feedback_card_game_required_setup → ✓ — widget decks public, `changeLayout VERTICAL`, card-player avatar; no hands so no image row.
- feedback_card_widget_defaults → deliberate — own starfield background instead of wood.
- feedback_getcardfield_vs_getobjectfield → ✓ — only `getObjectField` on `getDeckCards(...)` objects.
- feedback_card_json_required_fields / card_sets_format → ✓ — validator-clean, dict sets, unique names.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ — score, role, lists, videobox decks, layout; per-walk dicts and colours rebuilt at walk start.
- feedback_no_parallel_for_action_loops → ✓ — bare `[]` loop with `isActionLoop` set in the last group.
- feedback_posthandlers_and_duration → ✓ — no postHandlers; every SCWD duration is the `allConnectedUsers` ifElse.
- feedback_widget_hide_around_votes → ✓ — removeWidget / restoreWidget around the play-again vote.
- feedback_select_central_widget_deck_result → ✓ — `getCachedObjectValue(lastActionResult, currentPlayer, default)`.
- feedback_cache_repeated_subexpressions → ✓ — validator-clean after hoisting.
- describe: required fields, fixed section names, no `<b>`, `icon.png`, square text-free banner → ✓.

## How to play-test it (6 lines)

1. Open the staging setup with 3+ players; accept the tutorial once and check the 5 cards read well and do not replay on walk 2.
2. Walk 1 start: the widget should show the control row (Station / Oxygen: 25 / Walk 1 of 3 + five buttons) over 4 rows of 8 tier cards, tiers 1→4 top to bottom; every camera has a distinct border colour; the starter gets no direction prompt (nothing carried) and the roll card says where they landed, with their colour and "Name ↓" on that cell.
3. Take a sample: your videobox counter goes up, only you get the "Tier N sample secured" card, and the cell turns into the blank art; carrying makes your next Breathe drop the Oxygen label and your next prompt offers Deeper / Turn back — pick Turn back and check "Name ↑" and that you skip over an occupied cell on the way home.
4. Reach the station: the "Safe: …" label lists you, the roll card says "Back aboard", and you get no more prompts this walk; let the oxygen hit 0 with someone still outside — the alarm card fires, that player finishes the turn, then the walk-over card names them as losing their load.
5. Walk end: each safe player gets a reveal card showing the value faces and a score bump; the tether closes its gaps and the lost samples appear as a stack (counter 2–3) at the far end; walk 2 starts with the last-returned diver, and the "Walk 2 of 3" label updates.
6. After walk 3 the Reset / Keep / I'M SO DONE vote appears; Keep → a fresh 32-sample tether is laid out and scores persist; DONE → winner card. Also have a spectator join at a walk boundary and confirm they get the lowest score, a videobox pile and a camera colour on the next walk.

## Visual rework (2026-10-05, Ankit's play-test notes; on staging, awaiting his test)

Supersedes the board model above. Generators: gen_oxygen.py, gen_oxygen_cards.py, gen_oxygen_images.py (ox_0..25, walk_1..3), gen_oxygen_dice.py (dice Lotties), upload_oxygen_sounds.py.

- Widget [4,8], layout 60%, transparent image row 140, no deck labels. Cell 1 = oxygen picture card (ox_<n>), cell 2 = spacewalk (walk_<n>), cells 3-32 = tether cell_1..cell_30, all inspectDeck, no counters. 30 samples laid out 8/8/7/7 (one Tier 3 + one Tier 4 sit out at random).
- Pawns: createCard cardText = name on the player's colour (type pawn, name pawn_<id>), in off-board ship at the station. Each hop: step sound, highlight next cell (skipped on occupied cells), 1 s delay, unhighlight, move pawn. Landing cell keeps the diver's highlight.
- Action cards in hand (btn_* type action), dealt to the current player each turn, playableInclude per decision, played card re-dealt, recalled at turn end. Timeout = playOneRandomCard (Lucky Letters pattern).
- Roll: dice_roll.mp3 + animateBox dice_<lo><hi> on the roller's camera (delay 2), no notification.
- Back aboard: bank immediately (notification with value faces) + a safe card (station art, safe_1..6) into the videobox deck. Turn back now has a 3 s notification.
- Unverified: which card a cell displays when a pawn shares it with a sample; createCard text cards as pawns inside widget cells; playOneRandomCard picks among playable cards only.

## Second play-test (2026-10-05; on staging)

- Carried samples: an off-screen face-down deck per player, carry_<id> (created in Colour divers every walk). The videobox deck now only ever holds the safe card.
- visualSettings.isCardAnimationsOff = true. The hop loop only highlights + steps (sound); the pawn moves ONCE in Land, deck_at(oldPos) -> deck_at(landing).
- Back aboard: CC0 Success Fanfare Trumpets + astronaut-planting-a-flag Lottie (delay 3) on the camera; the bank notification is silent now. Lost in space: CC0 sad trombone + drifting-astronaut Lottie (delay 3) on every stranded camera; clap when everyone made it. gen_oxygen_media.py.
- Display tiles (ox_*, walk_*): cream panel #FFF1CE, amber edge, ink text - distinct from the navy track.
- Validator 0 / 1 (the image row, unchanged).

## 2026-10-05 (round 4) — on staging, read-back match
- Back-aboard notifications have no images (card faces / station were too small). The first player now simply
  rotates every spacewalk (was: whoever got back aboard last), and a new game no longer bumps it twice.

## 2026-10-05 — ON PRODUCTION (Ankit's call): `e908eb8f-da35-44f8-8f2d-33797de4cc7e`
- Deck promoted first (same id), then the setup via the admin prod button; tagged "new"; raw + describe read back
  identical. Future edits: PATCH the prod id (deck + setup), never the prod button again.
- Hop highlight 1 s -> 0.5 s (HOP_SECONDS) before the promotion.
