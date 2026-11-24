# Triplets — build status (2026-09-19)

Retheme of Trio. 3–6 players, ~15 min. Reveal cards one at a time — flip a face-down table card, or click any player's LOWEST / HIGHEST button to make them show that card from their sorted hand — and collect three of a kind. Three Triplets win the round; the Triplet of 7s wins instantly. Round wins are the big score, this round's Triplets the small one.

## Where it is

| thing | value |
|---|---|
| staging setup | `efd92e17-4d40-411e-87f0-c670c8a5726f` on `https://ptr.ludio.gg` (name **Triplets**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `ad49e4a4-ff70-46a7-a339-b5cb60effa03`, `script.name` = `triplets_cards` (POSTed once; no prior row existed — future updates must PATCH this id) |
| game JSON | `game_jsons/triplets.json` — **0 errors / 0 warnings** (template baseline piranha_puzzle.json: 2 / 12) |
| describe | `game_jsons/triplets_describe.json` — 0 errors; tags `card game`, `memory`, `filler`; url `dist_cards` |
| cards | `game_jsons/triplets_cards.json` — 36 cards (`c01_a` … `c12_c`, `rank` = `weight` = the number), one set `all`, 0 errors |
| generators | `scripts/triplets/gen_triplets_images.py` (Pillow art + Cloudinary upload, `--local`/`--sheet`), `gen_triplets_cards.py`, `gen_triplets.py` (game JSON), `push_staging.py` (deck POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify`, `--peek`), `verify_assets.py` (sha1 of live URLs vs local renders) |
| assets | Cloudinary `images/zee_games/triplets/` — `n1.png` … `n12.png` (500×800 faces: big number + baby animal: chick, duckling, piglet, lamb, kitten, puppy, bunny (7, gold frame + crown), calf, foal, fawn, cub, owlet), `cardback.png`, `lo_button.png`, `hi_button.png`, `banner.png` (1080², three fanned 7s, no text), `wallpaper.png`, `table.png` (widget + hand background). All version-less URLs; every one verified by sha1 against the local render. Map in `scripts/triplets/triplets_images.json`; contact sheet at `scripts/triplets/out/_sheet.png`. |

Play: `https://ptr.ludio.gg/?setup=efd92e17-4d40-411e-87f0-c670c8a5726f` (not opened by me — no live test, per brief).

## What was built

**Deck** (`triplets_cards`): 12 numbers × 3 copies, unique names so `cardNames` is unambiguous on `moveCards` / `recallCards`; `weight` == number so `dealDeck sortBy weight asc` deals sorted hands. Images are one face per number (shared by the three copies).

**Board**: central widget re-created every round from cached `widgetDims` / `widgetDecks`. Rows, top to bottom: **Lo buttons** (`lo_0..lo_{N-1}`, one per player, label "`<name> Lo`", empty deck showing the LOWEST image), **Hi buttons** (`hi_i`, "`<name> Hi`", HIGHEST image), then the **table cards** (`t_0..t_{T-1}`, single-card face-down decks) in rows of N. `dimensions = [2 + ceil(T/N), N]` → 3p 5×3, 4p 4×4, 5p 4×5, 6p 3×6. Triplet piles are the players' **videobox decks** (face-up; the top card shows the latest Triplet). A hidden `hold` deck is used to flip table cards back. The imported deck lives off-board as `supply`.

**Loop shape**: one `gameLoop` iteration = one **round** (Emeralds shape), so spectator transitions only fire between rounds, when every card is back in `supply`. Turns are a nested `[]` loop; the up-to-three reveals of a turn are a single `repeat: 3` group with per-action `turnOver` skips.

**Round start**: recompute counts from `handCounts` / `tableCounts` dicts keyed by `numPlayers` (3: 9+9, 4: 7+8, 5: 6+6, 6: 5+6), reset `tripletCount`, shuffle `supply`, `dealDeck` sorted hands, deal T table cards face-down (recording each deck's card name in `tableCardNames`), relabel the Lo/Hi decks with the current player names, create the widget, "Round N — X goes first" notification (5 s).

**A reveal** (`selectCentralWidgetDeck`, 40 s / 1 s if disconnected, no `defaultSelect`): clickable = un-flipped, un-taken table decks + Lo/Hi decks of players who still have un-revealed cards; clickable decks are highlighted. Result handling in one `saveValueInCache`:
- table click → `flipOverTopCard`, card name from `tableCardNames`;
- Lo/Hi click → target = `players[indexOf(loDecks|hiDecks, clicked)]`, `availNames = listsSubtract(handNames, revealedThisTurn)`, weights via `listByDictionary(availNames, cardWeights)`, min/max → card name. **Hand cards are never moved** for a reveal; asking the same player twice yields their next-lowest/highest automatically because revealed names are excluded. When a player's last un-revealed card has been shown, their Lo/Hi decks drop out of the clickable set for the rest of the turn;
- every reveal → a 3-s notification to everyone with the card image ("X flips a table card: it's a 7!" / "Y's lowest card is a 7!") and a text line saying first card / pair / no match;
- mismatch or timeout → `turnOver`; three matches → `triplet`.

**After the turn**: *Triplet* → the three cards move to the active player's videobox pile (`moveCards` from table decks, `recallCards` by name from hands), taken table decks are marked used, emptied hands retire their Lo/Hi decks (`deadDecks`), `tripletCount[player]++` → secondScore, "X made a Triplet of 7s!" notification with sound; `roundOver` if 3 Triplets or the 7s. *No Triplet* → every table card flipped this turn is moved to `hold` and back with `facedown: true` (the flip-back). Timeout → a 2-s "X ran out of time" card. Then `turnIdx++`.

**Round over**: +1 round win (main score) to the winner, `animateBox` + clap, result notification, then the Emeralds host vote (Reset / Keep / I'M SO DONE) wrapped in `removeWidget` / `restoreWidget`; Reset zeroes round wins. Piles, table and hands are recalled to `supply`; `currentMinScore`, `round++`, `starterIdx++`; `checkWinCondition` on "End round"; empty "Change players" group carries both spectator flags.

**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (the validator-approved hoisted enigma form used by Shark/Expired, `"Everybody!"` literal kept) → 5-card "Tutorial" group ending in `tutorial:false`; play-again vote + postGame winner notification from Emeralds (Willpower's hoisted form, `I'M SO DONE` / `Reset scores` literals kept); `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` ×2 in `beforeLoopActions`; `setImagesRow` 140 (non-premium hand strip) + `showAllPlayersHands` after each deal; `visualSettings` palette (`#f3f7f4` / `#342c48` / `#4a7c8c`) + `cardHandBackgroundImage`, zero per-action colours; every string in `strings.Default` (49 keys incl. `bannerImg`/`wallpaperImg`, vote targets + options, post-game copy).

**Spectators** (roster open): `turnSpectatorToPlayerActions` = newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`, `setRole player`, score ← `currentMinScore`, both `showScore`s, `createVideoboxDecks`, `changeLayout`. `turnPlayerToSpectatorActions` = `recallCards(oldPlayer → supply)`, players/numPlayers, `createVideoboxDecks`, `changeLayout`. Because transitions only run between rounds, the next Round start rebuilds hands, Lo/Hi labels and the widget for the new roster; no mid-round joins.

## Deviations from the brief / spec, and things I could not verify

1. **Widget layout.** The spec asked for "one 2-slot row per player" (`<name> Lo | <name> Hi`). That gives 6 player rows + table rows (up to 9–11 rows). Built instead: one row of all Lo buttons, one row of all Hi buttons (same column = same player, labels carry the name), table below — 3 to 5 rows total. Labels are exactly "`<name> Lo`" / "`<name> Hi`" as specified. If the per-player-row layout is preferred it is a change to `widgetDecks`/`widgetDims` in `round_start` (`gen_triplets.py`).
2. **Table cards for 3 players**: 9 cards in a 3-column grid (5 rows total) — the smallest cards of any player count. A 5-column layout would need filler decks; not built.
3. **`selectCentralWidgetDeck` with no `defaultSelect`**: on timeout the turn ends (`clicked` defaults to `"none"` via `getCachedObjectValue(lastActionResult, current, "none")`). Whether a timed-out action leaves `lastActionResult` as `{}` (fine) or undefined (would crash the lookup) is unverified — Expired takes the same bet. If it crashes, add `defaultSelect` = `randomElement(clickable)` (AFK then reveals at random).
4. **Flip-back** = `moveCards` to `hold` and back with `facedown: true`. No shipped game re-hides a card after `flipOverTopCard` (Knockout leaves them face-up), so this is the unproven step: if the card comes back face-up, the alternative is moving it out and re-dealing the whole table row.
5. **Clicking an empty deck** (the Lo/Hi buttons are empty decks with an `emptyImage` URL): Piranha selects empty destination decks and Categorical/Spectrum ship URL `emptyImage`s, so both halves are precedented, together unverified.
6. **`listByDictionary` / `getObjectFieldList(playerHand)`** drive the Lo/Hi pick — both documented (Basic/Advanced Selectors) and used on prod (trivia / Grapheme), but this exact chain (`listsSubtract` → `listByDictionary` → `minValue` → `indexOf` → `selectElement`) has not run in an engine. Sentinels (`append 99` / `append 0` / `append "none"`) keep every branch in-range under eager evaluation.
7. **`recallCards` with `cardNames`** (hand → videobox pile by name) is in the doc but I found no shipped game using the `cardNames` filter on `recallCards`; Emeralds uses it (`cardNames: ["guide"]`) in its spectator block, so it exists.
8. **Sorted hands after a Triplet**: cards are removed by name, so the remaining order stays sorted; the engine is never asked to re-sort.
9. **Re-creating the widget every round** (`createGenericCardWidget` with new dims/decks) follows Mad Match Up (every loop) and Emeralds (`recreateDecks`), needed because the deck list depends on the roster.
10. **Score model**: main score = round wins (persists across "Keep scores", `getPlayersWithMaxScore` decides the game), secondScore = Triplets this round (`showScore format` passed as a cached strings key — unproven for `format` specifically, as noted for Expired).
11. **Hand strip**: `showAllPlayersHands` + `setImagesRow 140` because the validator can't see the computed row count (treats the grid as non-premium). With 4–5 rows the open hands squeeze the board a little; players can collapse them. Drop both if it looks cramped.
12. **No `enlargeOnHover` / `inspectDeck`** anywhere — a hover tooltip on a face-down table deck could leak the card.
13. Spectators receive every notification, so a spectator sees every revealed card (same as anyone at the table would).
14. **Heads-up on Expired (not this game)**: the Card Actions doc says `createNotification.isAnnounceOnly: true` "creates a record in the history only" — Enigma uses it exactly that way (1-s clue log entries). Expired's private "You took: …" card is sent with `isAnnounceOnly`, so per the doc it will only appear in the history panel, not as a pop-up. Worth checking in the Expired play-test.

## Procedural notes

- Same pipeline as Expired: `/usr/bin/python3` for Pillow, scripts written with the Write tool and run by path, no heredocs / brace-quotes.
- The pre-created setup was a Piranha copy named "Triplets (WIP)" with the Spy Noir banner and `card game, social deduction` tags; the describe PATCH replaced name/banner/description/rules/tags/url. Two partial PATCHes both 200.
- Deck: `GET /api/deck` had no `triplets_cards` row → `POST` (201). Do not POST again.
- Cloudinary: brand-new public_ids, version-less URLs served the new bytes immediately (sha1 match on all 18).

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ — welcome, tutorial, 5-s round start, one 3-s card per reveal (this is the game's only way to show a hand card), Triplet / time-up / round-win cards; no per-turn "your turn" pop-ups (the prompt is on the widget).
- feedback_animatebox_empty_list → ✓ — the only animateBox targets `[current]`, never empty.
- feedback_showscore_usage → ✓ — main + secondScore set once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A — no playCards.
- feedback_adapted_game_win_condition → ✓ — `getPlayersWithMaxScore` + `playAgain` gate; the 3-Triplet / 7s rule ends the round, the host vote ends the game.
- feedback_default_team_colors / feedback_game_naming → N-A / ✓ (rethemed "Triplets").
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the game.
- feedback_card_game_required_setup → ✓ — every widget deck `public: true`, `changeLayout VERTICAL 45`, card-player avatar, `setImagesRow` + `showAllPlayersHands` after the deal.
- feedback_card_widget_defaults → deliberate — own soft-green `table.png` for widget + hand background (nursery theme) instead of wood.
- feedback_getcardfield_vs_getobjectfield → ✓ — only `getObjectField` / `getObjectFieldList` on `getDeckCards` / `playerHand` objects; no `getCardField`.
- feedback_card_json_required_fields / feedback_card_sets_format → ✓ — validator-clean; sets are `{name: 1}` dicts.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only, after every round.
- feedback_spectator_to_player_checklist → ✓ — score, role, lists, videobox decks, layout; hands/labels/widget rebuilt by the next Round start; leaving player's hand recalled.
- feedback_spectator_flag_placement → ✓ — flags on the empty trailing group; roster read only at Round start.
- feedback_no_parallel_for_action_loops → ✓ — bare `[]` turn loop with `isActionLoop` set in its last group; inner reveals via `repeat`.
- feedback_posthandlers_and_duration → ✓ — no postHandlers; the pick's duration is the `allConnectedUsers` ifElse.
- feedback_widget_hide_around_votes → ✓ — removeWidget / restoreWidget around the play-again vote.
- feedback_select_central_widget_deck_result → ✓ — `getCachedObjectValue(lastActionResult, current, "none")`.
- feedback_cache_repeated_subexpressions → ✓ — 0 validator warnings; intermediates (`availNames`, `pickW`, `currentPile`, …) cached once.
- feedback_parallel_block_patterns / feedback_cards_vs_votes → N-A — no parallel blocks; the only vote is the host play-again.
- describe: five description keys, fixed section names, no `<b>`, `icon.png`, square text-free banner, tags from the live set → ✓.
- validators → ✓ — game 0/0, describe 0, cards 0.

## How to play-test it (6 lines)

1. Open the staging setup with 3+ players (or bots); take the tutorial once — 5 cards, and it must not replay on round 2.
2. Round 1: the widget shows a row of "`<name> Lo`" LOWEST buttons, a row of "`<name> Hi`" HIGHEST buttons and 9/8/6/6 face-down cards; your own hand is open at the bottom and sorted low → high; the starter is highlighted with a 40-s prompt and the clickable decks glow.
3. Click a table card: it flips and everyone gets the 3-s card pop-up. Click a player's Lo/Hi: nobody's hand opens, everyone sees "Y's lowest card is a N!" with the picture; click the same button again and the next card up/down is shown.
4. Mismatch: the pop-up says "No match … turn over", the flipped table cards go face-down again in the same spots, and the next player is highlighted. Let a pick time out: "X ran out of time" and the turn passes.
5. Make a Triplet (or fake one by remembering two table cards + a known hand extreme): the three cards land face-up on the player's camera, the small score reads "Triplets: 1", and the reveal buttons of an emptied hand stop being clickable.
6. Reach 3 Triplets or grab the 7s: winner animation, +1 round win, then the Reset / Keep / I'M SO DONE vote; on Keep, round 2 re-deals with a new starter; DONE shows the winner card. Between rounds, have a spectator join and check they get the lowest score, a videobox pile and Lo/Hi buttons in round 2.
