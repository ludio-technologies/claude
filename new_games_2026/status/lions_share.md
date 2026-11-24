# The Lion's Share — build status (2026-09-19)

Licensed title (Robert Fisk / Doghalla Games), name kept, `licensed` tag added. 2–8 players, ~25 min. Simultaneous secret Heist-card pick → count-up 1–7 → token actions or a Thief's Dilemma on collisions; most money after 5 rounds wins, over 24 gets you punished by the Lion Boss.

## Where it is

| thing | value |
|---|---|
| staging setup | `5a289f54-f2bd-4601-a431-8fac50b0789a` on `https://ptr.ludio.gg` (name **The Lion's Share**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `d7319c55-f2d6-44d5-a82d-d5ddeb2ed812`, `script.name` = `lions_share_cards` (POSTed once — `GET /api/deck` had no row; future updates must PATCH this id) |
| game JSON | `game_jsons/lions_share.json` — **0 errors / 0 warnings** (531 KB, 118 top-level groups; the count-up is unrolled ×7) |
| describe | `game_jsons/lions_share_describe.json` — 0 errors; tags `card game`, `social deduction`, `push your luck`, `licensed`; url `dist_cards`; Duration "25 mins" = `time: 25` |
| cards | `game_jsons/lions_share_cards.json` — 58 cards (48 Heist `c<k>_<n>` + 10 tokens `tok_<v>`), sets `all / heist / tokens / c0..c7`, 0 errors |
| generators | `scripts/lions_share/gen_lions_share_images.py` (Pillow art + Cloudinary upload, `--local` to render only), `gen_lions_share_cards.py`, `gen_lions_share.py` (game JSON), `push_staging.py` (deck POST/PATCH → raw → describe → re-GET diff; `--verify`), `verify_assets.py` (sha1 of every live URL vs local render) |
| assets | Cloudinary `images/zee_games/lions_share/` — 83 files, all version-less, **all 83 sha1-verified against the local renders**: `heist_<k>_<n>` ×48, `heist_back`, `tok_1..10`, `back_green/purple/dark`, `empty_vault`, `empty_display`, `hist_empty_1..6`, `den`, `seven`, `swatch_0..7` (colour-role avatars), `banner` (1080², no text), `wallpaper`, `felt`. Map in `scripts/lions_share/lions_share_images.json`, contact sheet in `scripts/lions_share/out/_contact_sheet.jpg`. |

Play: `https://ptr.ludio.gg/?setup=5a289f54-f2bd-4601-a431-8fac50b0789a` (not opened by me — no live test, per brief).

## Placeholder payout table (in `strings.Default`, replace with the designer's board)

| number | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| **share** (each sharer, when nobody steals — or when 2+ steal) | 1 | 1 | 2 | 2 | 3 | 3 | 4 |
| **steal** (the lone thief) | 3 | 3 | 5 | 5 | 7 | 7 | 9 |

Every rule constant is a `strings.Default` key read at runtime — nothing is hard-coded in the logic:

| key | value | used for |
|---|---|---|
| `shareTable` / `stealTable` | dicts above | dilemma payouts, dilemma prompt, result card, tutorial |
| `maxMoney` | 24 | Lion Boss threshold (`score > maxMoney`) |
| `roundsTotal` | 5 | round counter, "final round" bust rule, copy |
| `handSize` | 6 | cards dealt per colour |
| `actionDesc` | dict 1–6 | the one-line action description in the count-up card |
| `colourNames` / `colourRoles` | 8 colours | player identity (fake roles with swatch avatars) |
| `vaultNames` / `displayNames` | slot display names | peek feedback |

Also in `strings`: 100+ copy keys (every notification/vote/prompt), `orientTargets` ("Play as printed" / "Play as a 7"), `shareStealTargets` ("SHARE" / "STEAL"), the kit targets/options, `bannerImg` / `wallpaperImg` / `boardBgImg`.

## What was built

**Deck** — 48 Heist cards (8 colours × 1–6; fields `colour`, `num`, `weight`) and 10 money tokens (`value`, `tokenColour`; odd = green, even = purple). Every card has a unique name so `moveCards.cardNames` is unambiguous. The whole set is imported once (`heist_pile`, `token_all`); colours are routed into eight `hand_src_<k>` decks by `cardNames` and dealt from there.

**Board** — central widget `[3, 6]`: row 0 = `pool_1..6` (the **Vault**, face-down, green/purple backs alternating so token colour is public), row 1 = `slot_1..4` (the **Display**, face-up) + two decorative decks (`seven`, `den` = Lion Boss), row 2 = `hist_1..6` (played cards by printed number, face-up, counter + inspect). Player identity = one fake role per colour (`showFakeRole`, swatch avatar) so the coloured cards in the history slots map to cameras. Face-down **videobox decks** hold the played Heist card during the pick, then the tokens the player takes (counter visible to all).

**Round** (one gameLoop iteration):
1. *New game* (first loop, and after Reset/Keep): recall every hand and history card into the pile, sort by colour, `showFakeRole` + `dealDeck` 6 per player, `showAllPlayersHands`.
2. *Round start*: tokens split by colour, shuffled, 2 green + 2 purple face-up into the Display, 3 + 3 face-down into the Vault (each placement = top-card name → `moveCards cardNames`); all per-round dicts reset; 4-s "Round R of 5" card.
3. *Pick* — smart-parallel `playCards` (face-down, `oneClick`, 45 s, `playOneRandomCard`) to each player's videobox; card number/name saved per `spaIndex`.
4. *Orientation* — widget hidden, smart-parallel **private** `createVote` per player: "You played a 3. Use it as a 3, or flip it to a 7?" (20 s, default = printed). This is how the "every card can be a 7" rule is implemented: the played card is consumed either way (rulebook), no permanent 7 card.
5. *Group by number* → `byNum[n]` lists.
6. *Count-up 1→7* (unrolled): for each n — reveal (`flipOverTopCard` on the videoboxes of everyone on n), announce card, move the cards to `hist_<printed number>`, then:
   - exactly one player and n ≤ 6 → the action: **1/2/3** peek k Vault tokens (private 4-s cards with the token image) then take one face-down token (private card, public counter); **4** joins the 7 Dilemma (spec's simplification — no rearranging); **5** take a Display token (public) then click a Vault token to refill the slot (revealed); **6** flip every Vault token, take two (public).
   - two or more players (or anyone at 7) → **Thief's Dilemma**: widget hidden, smart-parallel private SHARE/STEAL vote (25 s, default SHARE), payout from the tables, result card listing each choice and gain. A lone 7 votes too and simply gets whichever payout they chose (rulebook).
7. *Round end*: top token flipped on each videobox, per-player `updateScore` + results card ("Alice: 3 + 8 = 11 money"); Lion Boss check (score > `maxMoney` → set to `max(0, lowest non-bust − 1)`, or 0 in the final round); tokens returned; round++.
8. After round 5: Emeralds host vote (Reset / Keep / I'M SO DONE). Reset zeroes money; Reset or Keep starts a new 5-round game with fresh hands. DONE → **tie-break loop**: candidates with the best score; if more than one, a share/steal dilemma among them (all share = shared win, one thief wins, several thieves + a sharer → sharers win, all steal → those players drop out and the next richest are checked); `finalWinners` feeds `playersWinCondition` and `winnersInfo`.

**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (the validator-approved hoisted enigma form, `"Everybody!"` literal kept) → 6-card "Tutorial" group ending in `tutorial:false` (payout row and constants formatted from `strings` at runtime); play-again vote + postGame winner from Emeralds via the willpower hoisted form (`I'M SO DONE` / `Reset scores` literals kept); `winnersInfo.userIds`; `showScore` in `beforeLoopActions`; `visualSettings` palette `#fff2d6 / #20180f / #b0801e` + `increaseHandHeight` + felt hand background, zero per-action colours; `setImagesRow` 230 for the hand.

**Spectators** (roster open): joiner ← `waitingSpectator`, `players`/`numPlayers` via `allPlayers`, `setRole`, score = `currentMinScore`, `showScore`, videobox decks rebuilt, a colour from `freeColours` (colours released by leavers) else the next unused one, `showFakeRole`, `dealDeck min(6, cards left in that colour)`, `showPlayersHands`, `changeLayout`. Leaver = `players − allPlayers`: hand recalled to their colour deck, colour pushed to `freeColours`, videobox decks rebuilt, `changeLayout`. Both fire only on the trailing "Change players" group, when every videobox and the table are already empty.

## Deviations from the rules / spec, and assumptions to check in the play-test

1. **The 7 = orientation vote after the pick**, not a permanent 7th card. The rulebook says the played card goes to the board "regardless of whether they used it as a 7", so a 7 costs a card; a never-discarded 7 card would let a player play 7 every round for free. Cost: one extra one-click private vote per player per round (widget hidden meanwhile).
2. **Action 4 = flip to 7** (spec simplification). Two or more 4s are a normal 4 Dilemma; a lone 4 joins the 7 Dilemma and takes no other action.
3. **Lone 7 gets whichever payout they pick** (rulebook: "they have the choice of either share or steal money"). With the placeholder table that is a free 9 — the real board values decide whether that is right.
4. **Lion Boss timing**: the bust is evaluated at round end on the total (money only rises within a round, so "went over 24 at any point" ⇔ "over 24 at round end"), and the marker is placed at lowest−1 immediately instead of at the next round start (nothing happens in between). If everyone busts → 0. Final-round bust → 0 money (rulebook: "considered to have zero money").
5. **Tie-break "next in money"**: implemented as the best score among the remaining candidates (loop). Multiple sharers vs multiple thieves → all sharers share the win (rulebook only covers one sharer).
6. **2-player AI variant not built** (2 humans play the normal rules). Note for the designer if it matters.
7. **Taker is told the value of the token they took** (private card), even if they did not peek it. Physically you could look at your own collected token anyway; makes the 24-cap manageable.
8. **After action 6 every Vault token stays face-up** for the rest of the round; later 1/2/3 actions skip the peeks (`poolRevealed`) and just take. Action 5 with an empty Vault takes the Display token and leaves the slot empty. Action 6 with fewer than two face-down tokens takes none.
9. **AFK defaults**: random card (45 s), printed number (20 s), random legal token (25 s), SHARE (25 s). Disconnected actors get 1-s timers.
10. **Mid-game joiner** gets a full 6-card hand of a fresh colour (more choices than the others for the rest of that game) unless a leaver freed a colour, in which case they inherit that colour's unplayed cards.
11. **Dilemma money is not itemised on the round-end card** (only tokens are); it is already on the score when the dilemma resolves.

Engine assumptions not proven in a shipped game (pattern-backed, flagged):
- `createVote` with `private: true` inside a smart-parallel group is private to its single actor (Blank in 4 Words / Categorical run votes in smart-parallel; Hostile Takeover uses `private: true` sequentially).
- Per-branch `setCachedObjectFieldValue` writes into the same dict inside smart-parallel (`pickNum`, `playedAs`, `dilemmaChoice`) do not clobber each other (Dodgeball / Cops & Robbers do exactly this).
- `getCardField(lastActionResult.cards.0, …)` inside the parallel `playCards` (Hostile Takeover pattern).
- `dealDeck` with `qnt` passed as `cached` (`handSize`) and a computed `deck` name; `recallCards` to a computed deck name.
- `moveCards qnt:1 + cardNames` moves exactly that card; a card moved into a face-up deck (Display / history) shows face-up without a `facedown` flag (Rainbow Blackjack's draw pile → videobox).
- `flipOverTopCard` on a face-down custom deck reveals its only card and it stays revealed (Expired's reveal).
- `listToString(getObjectValues(shareTable), delimiter "/")` for the tutorial payout row.
- `showAllPlayersHands` only opens each player's own hand strip (validator doc + Hostile Takeover); hands stay private.
- `showFakeRole` with a swatch `avatar` on the fake role shows the colour by the camera.
- Group-level `skipCondition` on a smart-parallel group (Cops & Robbers precedent) and a `repeat` whose `qnt` is a selector.
- `getPlayerScore(playerId)` for the Lion Boss scan and tie-break.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ — welcome, tutorial, 6-s game start, 4-s round start, one 4-s card per called number, private peek/take cards, one dilemma result card, one round-results card; scores on-camera.
- feedback_animatebox_empty_list → N-A — no animateBox.
- feedback_showscore_usage → ✓ — once in beforeLoop, re-sent only in the joiner transition.
- feedback_playable_card_enforcement → ✓ — `playable: availableCards`; any card is legal (that is the game).
- feedback_adapted_game_win_condition → ✓ — `finalWinners` (tie-break) falling back to `getPlayersWithMaxScore`; `playAgain` gate.
- feedback_default_team_colors / game_naming → N-A / ✓ (licensed name kept, `licensed` tag).
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString`.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the game.
- feedback_card_game_required_setup → ✓ — every widget deck public, VERTICAL layout, transparent 230 image row, `showAllPlayersHands` after the deal, every `playCards` has a `notification`.
- feedback_card_widget_defaults → deliberate — own dark-green felt for the hoard.
- feedback_getcardfield_vs_getobjectfield → ✓ — `getCardField` only in the `playCards` svc; deck cards read with `getObjectField`.
- feedback_card_json_required_fields / card_sets_format → ✓ — validator-clean.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only, after round 5.
- feedback_spectator_to_player_checklist → ✓ — score, role, colour, hand, videobox decks, layout.
- feedback_no_parallel_for_action_loops → ✓ — the tie-break is a bare `[]` loop whose last group always sets `isActionLoop`.
- feedback_posthandlers_and_duration → ✓ — `playOneRandomCard` only on the timed pick; votes read `lastActionResult.voteResult`; every single-actor timer is the `allConnectedUsers` ifElse.
- feedback_widget_hide_around_votes → ✓ — removeWidget/restoreWidget around the orientation, dilemma, play-again and tie-break votes.
- feedback_select_central_widget_deck_result → ✓ — `getCachedObjectValue(lastActionResult, actor, default first legal deck)`, `defaultSelect` = randomElement.
- feedback_parallel_block_patterns → ✓ — smart blocks only; per-branch state keyed by `spaIndex`; no dependent blocks.
- describe: required fields, fixed section names, no `<b>`, `icon.png`, square banner without text → ✓.

## How to play-test it (6 lines)

1. Open the staging setup with 3+ players; accept the tutorial once to check the 6 cards read well (card 5 must show "1/1/2/2/3/3/4" and "3/3/5/5/7/7/9") and that it does not replay.
2. Round 1: everyone should see a colour badge by each camera, a 6-card hand, the Vault row (green/purple backs), 4 face-up Display tokens and six "PLAYED n" slots; play a card, then answer the private "printed or 7" vote.
3. Have two players play the same number: the count-up must reveal both cards, hide the board, give exactly those two a private SHARE/STEAL vote, and pay per the table (all share +share each; one thief +steal; two thieves nothing). Check the cards land in the right "PLAYED n" slot and the slot counter/inspect works.
4. Have a lone 2 peek twice (private cards only that player sees) then take one; a lone 5 take a Display token and refill it (the refill must show face-up); a lone 6 flip the whole Vault and take two; a lone 4 must join the 7 dilemma.
5. Round end: each videobox flips its top token, the results card lists every player's tokens and adds them to the money; push someone past 24 (Keep scores across games helps) and confirm the Lion Boss card drops them to lowest−1.
6. After round 5 the Reset / Keep / I'M SO DONE vote appears; DONE with two players tied must trigger the tie-break share/steal and announce the right winner; mid-game, let a spectator join at a round boundary and check they get a colour, a hand, and the lowest money.
