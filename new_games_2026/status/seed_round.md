# Seed Round — build status (2026-09-20)

Retheme of Startups (Oink Games). 3–7 players, ~20 min. Share-drafting majority game: draw from the deck (paying a coin onto every market card) or take a market card with its bounty, then invest a card into your portfolio or dump one on the market; strictly the most shares of a startup takes its BOARD SEAT; when the deck runs out every sole majority holder collects from every other holder. Most coins wins.

## Where it is

| thing | value |
|---|---|
| staging setup | `2bc73f91-8b90-4a06-b55a-0ceebd4c4aaf` on `https://ptr.ludio.gg` (name **Seed Round**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `8ffbdc40-d621-46cf-8f61-dbe95cbac484`, `script.name` = `seed_round_cards` (`GET /api/deck` had no row → POSTed once, 201; future updates must PATCH this id) |
| game JSON | `game_jsons/seed_round.json` — **0 errors / 0 warnings** (template baseline `game_jsons/expired.json`: 0 / 0) |
| describe | `game_jsons/seed_round_describe.json` — 0 errors; tags `card game`, `strategic`, `set collection`; url `dist_cards`; Duration "20 mins" = `time: 20` |
| cards | `game_jsons/seed_round_cards.json` — 47 cards (45 shares in 6 startups 5/6/7/8/9/10 + 2 button cards), one set `all`, 0 errors |
| generators | `scripts/seed_round/gen_seed_round_images.py` (Pillow art + Cloudinary upload, `--verify` sha1-checks live URLs), `gen_seed_round_cards.py`, `gen_seed_round.py` (game JSON), `push_staging.py` (deck GET→POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only) |
| assets | Cloudinary `images/zee_games/seed_round/` — `banner.png` (1080², no text), `wallpaper.png` (1600×900), `board.png` (widget background), `cardback.png`, `bloom/volt/nimbus/forge/tidal/orbit.png` (share faces), `empty_<startup>.png` (greyed slot art for empty grid cells), `btn_invest.png`, `btn_market.png` (button cards), `market_sign.png`, `founder.png` (row-label cell), `blank.png` (transparent). All 21 version-less URLs sha1-verified against local bytes. Map in `scripts/seed_round/seed_round_images.json`. |

Play: `https://ptr.ludio.gg/?setup=2bc73f91-8b90-4a06-b55a-0ceebd4c4aaf` (not opened by me — no live test, per brief).

## Board model

Central widget, **7 columns × (numPlayers + 2) rows**, `ratio "0.72"`, background `board`, rebuilt at the start of every game (so a roster change at the loop boundary gets its own row — Pickle/Roundabout re-create the widget with computed dimensions):

- **Row 0 — control**: `blank`, `deck` (face-down draw pile, counter, label "Draw: pay N" = the current player's price), `vault` (the 5 set-aside cards, face-down, counter, label "Set aside"), `blank`, `btn_invest`, `btn_market` (each holds one face-up button card from the deck, Oxygen pattern), `blank`.
- **Row 1 — market**: `market_sign` (label cell) + `mkt_<startup>` × 6. Cards of one startup share a slot (counter = cards for sale); the slot **label is the coin bounty** ("3 coins"), kept in the cached `mktCoins` dict. Empty slots show the greyed startup logo so the column is always identifiable.
- **Rows 2+ — portfolios**: `row_<i>` (founder art, label = player name) + `tab_<i>_<c>` × 6 per player; counter = shares held; label "BOARD SEAT" on the majority holder's cell. All 7 × 7 portfolio decks are created once in `beforeLoopActions`; the widget shows `sublist(allWidgetDecks, 0, 14 + 7·numPlayers)`.
- **Hands**: real hands (`dealDeck`, 3 cards, sorted by startup), `showAllPlayersHands` after each deal, transparent `setImagesRow` 140.
- **Coins = `score`** (`showScore`, order highest). Everyone is funded to 10 at the start of a game when `reset` is true (initially, and after a "Reset scores" vote); "Keep scores" carries your money into the next round.

## What was built

**Deck** (`seed_round_cards`, set `all`): `bloom_1..5`, `volt_1..6`, `nimbus_1..7`, `forge_1..8`, `tidal_1..9`, `orbit_1..10` (fields `suit` = `type` = startup id, `weight` = `rank` = startup index, `shares` = size) + `btn_invest`, `btn_market`. Unique names throughout.

**Game flow** (one gameLoop iteration = one full game):
1. *First iteration only*: Tutorial (5 cards) → Start recording.
2. *Every game*: Setup board (widget for the current roster) → Fund players (10 coins, if `reset`) → Gather portfolios (repeat 42: every cell → deck, labels cleared) → Gather market (6 slots + vault → deck, labels cleared) → New game (reset `chipOf`/`mktCoins`/payout dicts, shuffle, 5 cards → vault, deal 3 each, `showAllPlayersHands`) → Label portfolio rows → 5-s "Seed Round N — X opens the round" card.
3. *Turn loop* (`[]` nested loop, 15 groups): **Turn setup** (`coins = getPlayerScore`) → **Scan market** (repeat 6: `payCount` = cards of startups whose seat you do not hold, `takeDecks` = those slots, `myChips` = seats you hold) → **Draw or take** (`canDraw = coins ≥ payCount OR payCount == 0`; SCWD on `takeDecks` (+ `deck` if affordable), 30 s, default = deck when affordable else the first takeable slot; the deck label shows the price and the question lists your seats) → **Draw** (`dealDeck` 1, score −payCount) → **Pay the market** (repeat 6: `mktCoins[co] += cards in slot` unless you hold that seat; relabel) → **Take from market** (`dealDeck` 1 from the clicked slot, score += that slot's bounty, bounty → 0, label cleared) → **Destination options** (`canDump` = hand holds a startup other than the one just taken, via `unique(handSuits) − [takenCo]`) → **Invest or market?** (SCWD on `btn_invest`/`btn_market`, 20 s, default invest; skipped when only Invest is legal) → **Play a card** (`playCards` → staging deck `played`, `playableExclude.suits = [takenCo]` when dumping, `playOneRandomCard`, 30 s) → **Invest** (`played` → `tab_<me>_<startup>`) → **Scan rivals** (repeat numPlayers: max of the other players' counts) → **Board seat check** (strictly more than every rival AND not already mine → `chipOf[co] = me`, old holder's label cleared, mine labelled) → **To market** (`played` → `mkt_<startup>`) → **Turn summary** (one 4-s card to all: "X draws from the deck, paying 2 coin(s) into the market. / Invests in Volt - now 3 share(s). / X takes the Volt board seat!"; seat / coins / invest sound) → **Advance** (loop ends when the deck is empty or the safety cap hits).
4. *Payday*: "The deck is empty!" card → Hands join portfolios (repeat numPlayers × 6 `recallCards type=<startup>` into the right cell) → Find majorities (flattened repeat 6·numPlayers: `coMax`/`coHolder`/`coTie` dicts, boolean-flag pattern) → Startup lines (6 result lines: majority / tied / no investors) → Payouts (flattened repeat: for each (startup, player) that must pay: payer −shares, holder +3·shares, two separate `updateScore`s; `earned`/`paid` dicts) → Investor lines (per player: collected / paid / now N coins via `getPlayerScore`) → one 15-s "Payday" card + winner `animateBox` + clap.
5. Emeralds host vote (Reset / Keep / I'M SO DONE) with `removeWidget`/`restoreWidget`; `currentMinScore`, round++, starter rotates; `checkWinCondition` on "End round"; empty "Change players" group with both spectator flags.

**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (validator-approved hoisted form, `"Everybody!"` literal in svc) → 5-card "Tutorial" group ending in `tutorial:false`; play-again vote and postGame winner notification via the hoisted Emeralds form (`I'M SO DONE` / `Reset scores` literals kept); `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`; `visualSettings` (`#f4f1e8` / `#1c2030` / `#34a870`), zero per-action colours; 59 keys in `strings.Default` (all copy, `bannerImg`/`wallpaperImg`, vote targets + options, post-game copy, deck labels, `coNames` display dict). No content bank (the brief says none).

**Spectators** (roster open): `turnSpectatorToPlayerActions` = `newPlayer ← waitingSpectator`, players/numPlayers via `allPlayers`, `setRole player`, score ← `currentMinScore`, `showScore`, `changeLayout`; `turnPlayerToSpectatorActions` = players/numPlayers, `changeLayout`. Transitions fire only at the end-of-loop group, after hands and portfolios have been settled; the next "Setup board" rebuilds the widget with a row per current player and "Label portfolio rows" renames them, so nothing per-player is stranded. A joiner then gets funded with everyone else if the vote was "Reset scores".

## Deviations from the brief / original, and things I could not verify

1. **Payout uses the original's 1 → 3 coin flip** (`PAYOUT_MULT = 3` in `gen_seed_round.py`): the payer loses 1 coin per share, the majority holder receives 3 per share. The wave-3 spec line says "collects 1 coin per card"; the research file calls the 1→3 flip out as a core mechanic and the task said to follow the researched rules, so I kept it. One constant to change if you want flat 1:1 payouts.
2. **Market slots are per startup, coins pooled** — the brief asks for "a widget row with coin counters as labels", so cards of one startup share a slot and the taker collects the whole slot's bounty. Faithful when the market holds one card per startup (the common case); when two cards of the same startup are for sale the original would give each its own stack.
3. **Draw is disabled when you cannot afford the market price** (coins < payable cards). The original text does not say what happens then; because the payable cards are exactly the takeable ones, a legal take always exists. Debt only arises at payday (score can go negative, as the original's −1 chips).
4. **Turn cap**: a game also ends after `30 × numPlayers` turns (`TURN_CAP_PER_PLAYER`), announced as "Trading closes!". Without it a table that only ever takes-and-dumps could keep the deck untouched forever (AFK defaults draw when affordable, so only deliberate play can stall).
5. **AFK defaults**: take → the deck when affordable else the first takeable slot (30 s, 1 s if disconnected); destination → invest (20 s); card → `playOneRandomCard` among the legal cards (30 s).
6. **Hands open by default** (`showAllPlayersHands`) plus a 140-px transparent `setImagesRow`, although the board is 5–9 rows: the validator reads the widget's computed `dimensions` as 0 rows and demands both, and a 3–4 card hand players consult every turn is arguably better open anyway. Drop both (and accept 2 warnings) if the board is too squeezed.
7. **Multi-round option** of the original (2/1/−1 placings) not built; "Keep scores" carries money instead, which the original's coin flip already makes meaningful. "Reset scores" refunds everyone to 10.
8. **Spectator joiners get `currentMinScore`** (per the brief), not a fresh 10 — with "Keep scores" that is the fairest float; with "Reset scores" the next game funds them to 10 like everyone.
9. **Widget `[numPlayers+2, 7]` with `ratio "0.72"`** and `LAYOUT_PERCENT = 55` — 63 cells at 7 players; `enlargeOnHover` on every market/portfolio cell. Untested visually; both are one-line constants.
10. **`getPlayerScore(playerId)`** drives the affordability check and the payday lines; it is on prod only in Ankit's Trivia. If it returns a string, `greaterThanOrEqual(coins, payCount)` may misbehave — the fallback would be a cached `coins` dict mirrored on every `updateScore`.

**Engine assumptions still unverified (wave-1/2 ones inherited, per the wave-3 brief):**
- `createGenericCardWidget` called again on every game with **computed `dimensions`** and a **cached deck list** built by `sublist` (Pickle computes dims from a dict; Roundabout re-creates in the loop).
- `setDeckLabel` with a **cached/computed deck name** and a `""` label to clear (Willpower/Oxygen pattern); `createCustomDeck` with `label` computed via `formatString` at creation; `enlargeOnHover` on a deck that also has `counter`.
- `selectCentralWidgetDeck` with `decks` and `defaultSelect` both **cached** (Expired used a preset `defaultSelect`); `getCachedObjectValue(lastActionResult, currentPlayer, defaultValue: cached defaultDeck)`.
- `playCards` with **`playableExclude.suits` from a cached list** (Phantom Ink ships a preset list and a computed ifElse); `target: "played"` staging deck then `moveCards` on to the real cell; `lastActionResult.cards.0` shape after `playOneRandomCard`.
- `dealDeck` from a **widget slot deck** (`mkt_<co>`, cached `deck`) into a hand with `qnt 1, sortBy weight`; `dealDeck` carrying `sounds.list` (2 prod uses).
- `recallCards` with `type` filter into a computed deck name (An Apple a Day does it with preset decks).
- `getObjectFieldList(playerHand(p), "suit")` → `unique` → `listsSubtract` for the dump legality; `listsSubtract` on a single-element list containing `""` (the draw case) removing nothing.
- `moveCards` with no `qnt` emptying a multi-card cell into the deck (gather); `moveCards qnt 5` deck → vault; `createDict(keys=companies, values=createItemList(6, false))` and reading a boolean back with `defaultValue: false`.
- `equals` on player-id strings vs `""` (seat holder "nobody" sentinel); `indexOf` returning −1 feeding a deck name that is only used in a skipped action.
- Two `updateScore`s in one repeat iteration (payer, holder) — kept separate so no action lists a player twice.
- `getPlayerNamesByIds([])` evaluated eagerly (empty holder) inside an `ifElse` branch that is not selected.
- `isAnnounceOnly` is **not** used anywhere (history-only, per the brief).

## Procedural notes

- Same environment as waves 1–2: Pillow only in `/usr/bin/python3`; every script written with Write and run by absolute path; `sed -i` with a `\n`-free pattern still tripped the process-substitution guard once — use the Edit tool for generator tweaks.
- Validator nits pre-empted: strings key `chipLine` collided with a gameplay var (renamed `chipLineFmt`); three `getCachedValue` wrappers inside `logicalAND/OR` replaced with `type: cached`; every list that feeds `contains`/`append` seeded in the initial cache.
- The staging setup arrived as "Seed Round (WIP)" (an Expired copy with Expired's banner/tags/rules); the describe PATCH renamed it to "Seed Round" and replaced banner/description/rules/tags/url.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ — welcome, tutorial, 5-s game start, one 4-s summary per turn (the only place the draw price paid / bounty collected is spelled out), 4-s deck-empty card, one 15-s payday card.
- feedback_animatebox_empty_list → ✓ — `getPlayersWithMaxScore` is never empty with ≥ 1 player.
- feedback_showscore_usage → ✓ — once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ — `playable: availableCards` + `playableExclude.suits` for the dump rule; the card-first choice is otherwise free by design.
- feedback_adapted_game_win_condition → ✓ — `getPlayersWithMaxScore` + `playAgain` gate; one game per loop iteration triggers the host vote.
- feedback_default_team_colors / game_naming → N-A / ✓ (rethemed "Seed Round", own startups, own art, own copy — no Oink names or animals).
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the game.
- feedback_card_game_required_setup → ✓ — every widget deck `public: true`, `changeLayout VERTICAL 55%`, `playCards` carries a `notification`, card-player avatar.
- feedback_card_widget_defaults → deliberate — own grid-paper board instead of wood (boardroom theme).
- feedback_getcardfield_vs_getobjectfield → ✓ — `getCardField` only inside the `playCards` svc; `getObjectFieldList` on `playerHand` objects.
- feedback_card_json_required_fields / card_sets_format → ✓ — validator-clean, dict sets, unique names, `suit`+`type` on every card.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only, widget hidden around it.
- feedback_spectator_to_player_checklist → ✓ — score, role, lists, layout; hands/rows/dicts rebuilt at the next game start; both flags on the end-of-loop group.
- feedback_no_parallel_for_action_loops → ✓ — bare `[]` loop with `isActionLoop` set in the last group.
- feedback_posthandlers_and_duration → ✓ — `playOneRandomCard` on the timed `playCards`; every SCWD/playCards duration is the `allConnectedUsers` ifElse.
- feedback_widget_hide_around_votes → ✓ — removeWidget / restoreWidget around the play-again vote; no other votes in the loop.
- feedback_select_central_widget_deck_result → ✓ — `getCachedObjectValue(lastActionResult, currentPlayer, default)`.
- feedback_cache_repeated_subexpressions → ✓ — validator-clean.
- feedback_deck_vs_hand_movement → ✓ — deck→hand only via `dealDeck`, hand→deck only via `recallCards`, deck→deck via `moveCards`.
- describe: required fields, fixed section names, no `<b>`, `icon.png`, square text-free banner → ✓.
- reference_<game>_setup memory → N-A — this status file is the record (brief's deliverable list); no memory note written.

## How to play-test it (6 lines)

1. Open the staging setup with 3+ players (or bots); accept the tutorial once and check the 5 cards read well and do not replay on game 2.
2. Game start: every camera shows 10; the widget shows the control row (Draw: pay 0 / Set aside 5 / Invest / Market), the market row with six greyed startup slots, and one labelled row per player; each hand has 3 cards sorted by startup.
3. First turn: click the deck — your hand grows to 4, nobody pays (empty market); choose Market and dump a card: it appears in that startup's slot. Next player: the deck label should read "Draw: pay 1"; drawing costs them 1 coin and the slot label becomes "1 coin"; a later player who takes it should get +1 and the label should clear.
4. Invest until you have strictly the most of a startup: your cell gets "BOARD SEAT" and the summary card says so; on your next turn the question lists that seat, its market slot is not clickable, and drawing does not charge you for it; tie a rival's count and confirm the seat does NOT move.
5. Take a startup from the market and confirm Market is either not offered (hand is all that startup) or refuses that startup's cards when dumping; let a timer run out and confirm the defaults (draw / invest / random legal card).
6. Run the deck out: "The deck is empty!", hands land in the right cells, the Payday card lists each startup's majority (or tie) and each investor's collected / paid / total with the 1→3 flip (payer −N, holder +3N), the leader gets the winner animation; then the Reset / Keep / I'M SO DONE vote — Keep should carry coins into a fresh deal, Reset should refund everyone to 10, and a spectator joining at that boundary should get their own row next game.
