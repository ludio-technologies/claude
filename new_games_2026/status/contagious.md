# Contagious — build status (2026-09-20)

Retheme of Growl (office-cold theme). 4–10 players, fixed roster, ~15 min. Your hand is your status: 3 net Sneezes and you secretly become a Carrier for good, 3 net Sick Days and you are out. Draw-and-give by day, silent simultaneous passing to both neighbours at night, reveal after the third night.

## Where it is

| thing | value |
|---|---|
| staging setup | `1ad356ab-ba2c-4ffb-9baa-dbc37656d417` on `https://ptr.ludio.gg` (name **Contagious**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `d1fb7638-5cfa-4fc7-b72c-2068690a5f50`, `script.name` = `contagious_cards` (`GET /api/deck` had no row → POSTed once, 201; future updates must PATCH this id) |
| game JSON | `game_jsons/contagious.json` — **0 errors / 0 warnings** (184 KB, 27 top-level groups, two `[]` loops) |
| describe | `game_jsons/contagious_describe.json` — 0 errors; tags `social deduction`, `card game`, `player elimination`; url `dist_cards`; Duration "15 mins" = `time: 15` |
| cards | `game_jsons/contagious_cards.json` — 51 cards (48 game cards + `night_1`, `night_2`, `final_night`), sets `all`, `nights`, `4`..`10`; 0 errors |
| generators | `scripts/contagious/gen_contagious_images.py` (Pillow art + Cloudinary upload + sha1 read-back, `--local` to render only), `gen_contagious_cards.py`, `gen_contagious.py` (game JSON), `push_staging.py` (deck POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only) |
| assets | Cloudinary `images/zee_games/contagious/` — 14 files, all version-less, **all sha1-verified against the local renders**: `sneeze`, `sickday`, `vitamin`, `tissue`, `coffee`, `night`, `final_night` (600×840 faces), `cardback`, `empty_slot` (the "In play" placeholder), `role_healthy`, `role_carrier` (400² status badges), `banner` (1080², no text), `wallpaper` (1600×900), `cheatsheet` (1400×1000, wired to `gameInitOptions.cheatsheet`). Map in `scripts/contagious/contagious_images.json`, contact sheet in `scripts/contagious/out/_contact_sheet.jpg`. |

Play: `https://ptr.ludio.gg/?setup=1ad356ab-ba2c-4ffb-9baa-dbc37656d417` (not opened by me — no live test, per brief).

## Card counts and rule interpretation (the summary leaves these open)

Growl says "48 game cards" and "remove the 6+ cards at 4–5 players, the 9+ cards below 9" but the public summary gives no per-kind split, so this is ours (all data in the cards JSON `tier` field + one set per player count; the game imports `cached.set: numPlayers`):

| kind (Growl) | total | base 4–5p | +6p | +9p | icon |
|---|---|---|---|---|---|
| Sneeze (Bite) | 14 | 10 | 2 | 2 | bite — 3 net = Carrier |
| Sick Day (Wound) | 12 | 9 | 2 | 1 | wound — 3 net = out |
| Vitamins (Charm) | 6 | 4 | 1 | 1 | cancels a Sneeze |
| Tissues (Salve) | 6 | 4 | 1 | 1 | cancels a Sick Day |
| Coffee (Gold) | 10 | 9 | 0 | 1 | +1 point if your team wins |

Deck after the deal (4 cards each): 4p 20, 5p 16, 6p 18, 7p 14, 8p 10, 9p 12, 10p 8 draws — Growl games really are that short at high counts.

Interpretations, each a `strings.Default` key so they can be changed without touching logic:
- **Carrier Zero count** (`carrierZeroByPlayers`): 4–5p → 1, 6–8p → 2, 9–10p → 3. The starter cards (`starterNamesByPlayers`) are that many Sneezes plus Coffees for the rest, dealt one each after the 3-card deal; a starter-Sneeze holder is a Carrier at 1 bite (Wolf Zero), a Coffee holder starts Healthy.
- **Nights: 2 Night Shifts + 1 Final Shift** (three passing rounds), per the rulebook — the wave-4 brief's "3 Night + 1 Final" was read as the rulebook's three nights total. Night 1 falls after `floor(D/3)` draws, Night 2 after `floor(2D/3)`, the Final Shift when the pile is empty (`nightAt`). The turn on which a night "comes up" is consumed, as in Growl.
- Growl's night cards are physically in the deck; here the pile is a face-up custom deck whose label counts down "night shift in N" (Growl players can see roughly where the Night cards sit, so this is not extra information), and the Night card is moved from a 3-card "Night shifts" pile into the "In play" slot when it falls. Rematches restack the pile in order.
- Effect cards / Objective cards / expansions: not built (base Growl icons only).
- **Winner banner = most Coffee points** (`getPlayersWithMaxScore`), Growl's "most gold tokens is crowned" meta-rule — the team result is announced in-game with everyone's status revealed; the winning team scores 1 + Coffee in hand each. Across rematches the points accumulate unless the host resets them.
- "Immediately ends with two or fewer alive" → the round finishes its current step, then the reveal (Healthy alive = Healthy win).
- A human who crosses 3 bites and 3 wounds at once dies as a Carrier (bites resolved before wounds, rulebook).
- Left/right neighbours = the previous/next living player in the roster order (`nextPlayer`/`prevPlayer` over `intersect(players, allLivePlayers)`), dead players skipped.

## What was built

**Deck** (`contagious_cards`): `sneeze_1..14`, `sickday_1..12`, `vitamin_1..6`, `tissue_1..6`, `coffee_1..10` (fields `type`, `tier`, `weight` so hands group by kind) + the three night cards. Icon counting is per card NAME: five 0/1 dicts in `strings` (`sneezeByName`, `vitaminByName`, …) summed with Rainbow Blackjack's prod-proven `fetchHandField(name) → listByDictionary → concat([0]) → sumAllElementsList` chain, so no custom card field is read at runtime.

**Table**: central widget `[1, 3]` = `draw` (face-up pile, counter, countdown label) | `drawn` ("In play" slot, empty-slot image) | `night_pile` (counter = nights left). Hands are real (private), `showAllPlayersHands` after the deal, wood hand background, `setImagesRow` 230, VERTICAL 35 %. Face-down `createVideoboxDecks` (counter on, cardback) receive the night passes, so everyone sees "2 cards" land by each camera without seeing what. Ten hidden `inbox_k` decks stage the received cards on the way into hands (moveCards videobox→inbox is NMP's prod pattern; dealDeck from a custom deck is everywhere). Status = two fake roles (`healthy` / `carrier`, own badges) shown to self only; revealed to all at game end; `hideRole` on rematch.

**Game structure** (one gameLoop iteration = one game; nested `[]` loop = one turn):

- *Rematch* (loop > 0): restore widget, `makeAllPlayersAlive`, `hideRole`, recall every hand and every stray deck (starters, slot, inboxes, videoboxes, night cards) back into the pile.
- *Deal*: starters set aside by name → shuffle → 3 cards each → a `[]` loop re-deals anyone holding three Sick Days (rulebook) → starter card each → Carrier Zero = holds a starter Sneeze → quiet status pass (3 Sneezes in the opening hand = Carrier) → private briefing (badge + card) → the **Sniff** at 8+ players (Carriers told each other's names) → `nightAt` seeded from the pile size, starter rotates with `gameNum`, 6-s banner.
- *Turn setup*: actor = `players[turnIdx]`; dead actors' turns are skipped end to end; `isNight` = alive actor and `drawn >= nightAt[nightsDone]`.
- *Draw and give*: top card by name → "In play" slot → actor highlighted → **`createCardVote`** over the other living players (board stays visible; 25 s / 1 s if disconnected; AFK → random living player) → arrow → `dealDeck` from the slot to the target (hand stays sorted) → 3-s "Bob gets a Sneeze from Alice" card with the card image.
- *Status check* (after every card movement, day and night): per player, net bites / net wounds from the hand; new Carrier → sticky `carriers` list + `showFakeRole carrier` to self + private "You caught it" card; 3 net wounds → `killPlayers` + public "X is off sick" card that does not name the team.
- *Night shift*: Night card into the slot, 7-s gong card ("Night Shift n of 3" / "FINAL Night Shift") → **pre-check**: a living player with fewer than 2 legal cards (hand minus Sneezes for Healthy players) collapses (rulebook) → seating (`aliveOrdered`, `canPass` = more than 2 alive) → **everyone muted** (Royal Mafia's `mutePlayers` snapshot / `restoreMuteStatus` pair) → per-passer lookups keyed by index (`passerByIdx`, `leftBoxByIdx`, `rightBoxByIdx`, `legalByIdx`) → **smart-parallel `playCards` ×2** (to the left neighbour's videobox, then the right's; face-down; `playableInclude.cards` = the legal names, minus the card already passed; 40 s; `playOneRandomCard`) → collect (videobox → inbox → hand) → unmute + "night is over" card → status check → Night card to `night_done`, `nightsDone++`.
- *Turn end*: `turnIdx++`, pile label re-counted, `gameDone` = three nights passed or ≤ 2 alive.
- *Game over*: `humans = players − carriers`; Healthy win iff a human is alive; every status badge shown to everyone; 10-s reveal card (Carriers / Healthy lists, winner header); winners +1 + Coffee each (one `updateScore` per player); `animateBox` + clap; `finalWinners = getPlayersWithMaxScore()`; widget hidden → Emeralds host vote (Reset / Keep / I'M SO DONE) → `End game` with `checkWinCondition`.

**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (shark/enigma hoisted form, `"Everybody!"` literal kept) → 6-card "Tutorial" group ending in `tutorial:false`; Emeralds play-again vote + postGame winner notification (willpower's hoisted form, `I'M SO DONE` / `Reset scores` literals kept); `playersWinCondition.winners = getPlayerNamesByIds(finalWinners)`, `winnersInfo.userIds = finalWinners`; `showScore` in `beforeLoopActions`; `visualSettings` palette (`#eef7f2` / `#1e2933` / `#218076`), zero per-action colours; all 71 strings in `strings.Default` (copy, `bannerImg`/`wallpaperImg`, the kit's targets + `pollVoteTargetsOptions`, `kindArticle`, the rule data). Roster fixed: no spectator sections, no flags, `allowSpectatorBecomePlayer/allowPlayerBecomeSpectator: false`.

## Deviations, and engine assumptions to check in the play-test

1. **Nights are tracked by draw count, not by cards physically inside the pile** (see above). Deterministic; the countdown label is the only extra information versus the physical game.
2. **AFK at night = `playOneRandomCard`.** If the engine's random pick ignores `playableInclude`, an AFK Healthy player could pass a Sneeze. The include list is enforced for real clicks either way. Disconnected passers resolve in 1 s (also random).
3. **The mute.** Growl's silence rule is implemented with Royal Mafia's `mutePlayers(MUTED_BY_ADMIN)` → snapshot → `restoreMuteStatus` pair (prod pattern). If restoring misbehaves, drop the "Night: silence" / first action of "Night: lights on" groups in `gen_contagious.py` and rebuild.
4. **Private notifications reach spectators** (engine behaviour): a spectator sees "You are a Carrier" / "You caught it" cards. Same limitation as the other hidden-role builds.
5. **Dead players keep their hand strip** (hidden to others, as in Growl's face-down cards) and are excluded from targets, turns and passing. Their badge is revealed with everyone else's at the end.
6. **Coffee points use the main score** (no secondScore). "Reset scores" zeroes them.
7. Engine assumptions not proven in a shipped game (pattern-backed, flagged):
   - `createDeck` with `cached.set: numPlayers` (Things-to-remember rule; the sets are named `"4"`..`"10"`).
   - `getDeckCards(draw)[0]` is the visible top card (Lion's Share assumes the same); if it is the bottom, the vote names/moves the right card but the pile's visible top would differ from it.
   - `moveCards … cardNames` puts the card on TOP of the destination (only affects which Night card shows on top of the "Night shifts" pile — the night that falls is chosen by name).
   - `intersect(players, allLivePlayers)` keeps `players` order (seating for neighbours); `nextPlayer` / `prevPlayer` over that list.
   - `dealDeck` from a videobox-fed custom deck with `qnt` = its card count as `cached`; `moveCards` from `videobox_<id>` to a custom deck (NMP prod pattern).
   - Per-branch `setCachedObjectFieldValue` into `passedLeft` inside the smart-parallel block (Lion's Share / Cops & Robbers pattern), and `getCardField(lastActionResult.cards.0)` in that `playCards` svc.
   - Group-level `skipCondition` on a smart-parallel group (Cops & Robbers precedent) — every action inside also carries the same skip, and the `repeat qnt` / `parallel qnt` are `cached("nAlive")`.
   - `createCardVote` with `allowSkipping: false` and a computed `duration`; empty `voteResult` on timeout → random target (NMP / RBJ pattern).
   - `showFakeRole from:[p] to:[p]` is visible only to that player; `hideRole from players to players` clears both the self-badges and the end-of-game reveal for a rematch.
   - `listByDictionary` over a `strings` dict (RBJ does it over a cached dict) and `fetchHandField(p, "name")` (RBJ, prod).
   - `killPlayers` inside a `repeat` group keeps the dead player's hand; `makeAllPlayersAlive` mid-loop revives for the rematch (Hostile Takeover's assumption).
8. Validator: 0/0 on game, describe and cards. The pre-created staging setup was a Lion's Share copy named "Contagious (WIP)" with Lion's Share's describe/tags (`licensed`); the describe PATCH replaced all of it and set the final name.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ — welcome, tutorial, 6-s game start, one private status card, one 3-s give card per turn (the core public event), 7-s night card, 5-s night-over card, one card per carrier/death, one reveal card; scores on-camera.
- feedback_animatebox_empty_list → ✓ — the only `animateBox` runs on `winners`, never empty (a Carrier Zero always exists; Healthy win requires a living human).
- feedback_showscore_usage → ✓ — once in beforeLoop; no spectator transitions to re-send it.
- feedback_playable_card_enforcement → ✓ — `playableInclude.cards` on both night passes (Healthy players cannot pass Sneezes; the card already passed left is excluded from the right pass); the day "give" is a target vote, the card itself is forced.
- feedback_adapted_game_win_condition → ✓ — `finalWinners = getPlayersWithMaxScore()` at game end, `gameOverCondition = NOT playAgain`, Emeralds host vote gates the end.
- feedback_default_team_colors / feedback_game_naming → N-A / ✓ (rethemed "Contagious", own card names and art).
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the session.
- feedback_card_game_required_setup → ✓ — every widget deck public, VERTICAL layout, transparent 230 image row after the tutorial vote, `showAllPlayersHands` after the deal, standard player avatar, every `playCards` has a `notification`.
- feedback_card_widget_defaults → ✓ — wood texture for the hand and the widget.
- feedback_getcardfield_vs_getobjectfield → ✓ — `getCardField` only on `lastActionResult.cards.0` inside the night `playCards`; deck cards read with `getObjectField`, hands with `fetchHandField`.
- feedback_card_json_required_fields / card_sets_format → ✓ — validator-clean, `{name: 1}` sets.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only, after each game.
- feedback_spectator_to_player_checklist → N-A — roster fixed.
- feedback_no_parallel_for_action_loops → ✓ — both `[]` loops (re-deal, turns) are bare lists whose last group sets `isActionLoop`; the only `parallel` block is the smart night pass.
- feedback_posthandlers_and_duration → ✓ — `playOneRandomCard` only on the timed night passes; the give vote reads `lastActionResult.voteResult` (no postHandler); every single-actor timer is the `allConnectedUsers` ifElse.
- feedback_voteresult_shape → ✓ — the give target is `selectElement(append(voteResult, random), 0)`.
- feedback_widget_hide_around_votes → ✓ — the give vote is a `createCardVote` (board visible by design); the widget is hidden for the play-again vote and restored on rematch.
- feedback_parallel_block_patterns → ✓ — smart block only; per-branch state keyed by `spaIndex`; per-action skips inside; no dependent blocks.
- feedback_cards_vs_votes → ✓ — "who gets it" is a camera vote; cards only where a card is physically chosen (night passes).
- describe: required fields, fixed section names, no `<b>`, `icon.png`, square banner without text → ✓.

## How to play-test it (6 lines)

1. Open the staging setup with 4+ players (bots fine for AFK paths); take the tutorial once and check the 6 cards read well and do not replay; the cheatsheet must also be under the in-game "Cheatsheet" button.
2. Deal: everyone should see a 4-card hand, a private "You are Healthy / a Carrier" card and a matching badge only on their own camera; the widget shows the face-up pile with "night shift in N", the empty "In play" slot and the "Night shifts" pile with counter 3. With 8+ players the Carriers should get the "Fellow Carriers" card.
3. Day turn: the highlighted player gets "you drew a Sneeze - click the colleague who gets it" with the board still visible and only living players clickable; the card should appear in the slot, an arrow should point at the target, the 3-s give card should show, and the card must land sorted in the target's hand. Let a timer run out: a random living player must receive it.
4. Give someone 3 Sneezes (or 4 Sneezes + 1 Vitamins is still only 2): they alone should get "You caught it!" and a Carrier badge; give someone 3 Sick Days (Tissues cancel): everyone sees "X is off sick", X's camera is dead, X is no longer clickable, and X's turn is skipped.
5. Night: when the pile label hits 0 the next living player's turn should show the Night card in the slot, play the gong, mute everyone, and give every living player TWO face-down "slide to <name>" picks (a Healthy player must not be able to pick a Sneeze; a Carrier can); two face-down cards should appear by each camera, then vanish into hands, mics come back, and any newly bitten player is told. A Healthy player holding e.g. 3 Sneezes + 1 Vitamins should collapse before the pass.
6. After the third night (or when 2 or fewer are alive): everyone's badge should flip visible to all, the reveal card should name the Carriers and the winning team, winners' scores should rise by 1 + their Coffees, then the Reset / Keep / I'M SO DONE vote; choose Keep and check the rematch revives the dead, clears the badges, rebuilds the pile (counter back to the full size, "Night shifts" back to 3) and rotates the starting player; DONE must end with the top-scorer's winner card.
