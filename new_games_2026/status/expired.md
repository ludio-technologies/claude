# Expired — build status (2026-09-19)

Retheme of That's Not Lemonade. 2–6 players, ~10 min. Push-your-luck: take cartons from a shared fridge one at a time or pass; an uncancelled Expired spoils your round; first to 3 round wins.

## Where it is

| thing | value |
|---|---|
| staging setup | `c94d909c-29a8-443b-8fa9-14eed5900550` on `https://ptr.ludio.gg` (name **Expired**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `5ccdd33c-98af-48fe-95db-feccf9cddbac`, `script.name` = `expired_cards` (POSTed once; there was no prior row — future updates must PATCH this id) |
| game JSON | `game_jsons/expired.json` — **0 errors / 0 warnings** (template baseline shark.json: 0 / 9) |
| describe | `game_jsons/expired_describe.json` — 0 errors; tags `card game`, `push your luck`, `filler`; url `dist_cards` |
| cards | `game_jsons/expired_cards.json` — 18 cards, 0 errors |
| generators | `scripts/expired/gen_expired_images.py` (Pillow art + Cloudinary upload), `gen_expired_cards.py`, `gen_expired.py` (game JSON), `push_staging.py` (deck + raw + describe + read-back diff; `--verify` for diff only) |
| assets | Cloudinary `images/zee_games/expired/` — `banner.png` (1080²), `wallpaper.png`, `shelf.png` (widget bg), `cardback.png`, `pass_icon.png`, `fresh.png`, `double.png`, `ice.png`, `expired.png`. All version-less URLs, bytes verified by sha1 against the live URL. Map in `scripts/expired/expired_images.json`. |

Play: `https://ptr.ludio.gg/?setup=c94d909c-29a8-443b-8fa9-14eed5900550` (not opened by me — no live test, per brief).

## What was built

**Deck** (`expired_cards`, one set `all`): `fresh_1..8` (points 1), `double_1..2` (points 2), `ice_1..4` (ice 1), `expired_1..4` (expired 1). Every card has a unique name so `moveCards.cardNames` is unambiguous; fields `type / points / ice / expired / weight`. Four rendered faces (one per type) + cardback.

**Board**: central widget `[1,3]` = `fridge` (face-down draw pile, counter, label "Fridge"), `buried` (face-down, counter), `pass` (empty deck showing a PASS stop-sign via `emptyImage`). Player piles are face-down **videobox decks** with counters (`createVideoboxDecks facedown+counter+cardback`). The imported deck lives off-board as `supply` and is emptied into `fridge` once in `beforeLoopActions`.

**Round** (one gameLoop iteration):
1. *Round start*: rotate starter (`starterIdx % numPlayers`), reset per-round counters, clear carton points (secondScore → 0), bench/unbench `fresh_7`+`fresh_8` into a hidden `bench` deck depending on `numPlayers ≤ 3`, shuffle, bury the top card (`moveCards qnt 1 + cardNames`), 4-s "Round N — X opens the fridge first, N cartons inside" notification.
2. *Turn loop* (`[]` nested loop): current = `players[turnIdx]`; skipped if they already passed. `selectCentralWidgetDeck` on `["fridge","pass"]`, 25 s (1 s if disconnected), `defaultSelect: "pass"`. **Take** → `moveCards fridge → videobox_<player>` (qnt 1, cardNames, facedown), per-player counters (`pileFresh/Double/Ice/Exp/N` dicts) bumped, flip sound to all, and a **private announce-only notification** to the taker with the card image and their running tally (+ "you are spoiled" warning when Expired > Ice). **Pass** → removed from `active`, announce-only "X passes" to all. Loop ends when `active` is empty or the fridge is empty.
3. *Reveal* (repeat numPlayers): compute points, spoiled = Expired > Ice, score = spoiled ? 0 : Fresh + 2·Double, tie-break rank = score·10 + Ice; `flipOverTopCard` on each non-empty pile; build a per-player results line.
4. *Round winners*: max rank > 0 → all players at that rank get **+1 round win** (main score); everyone's carton points set as **secondScore** ("N pts"); winner `animateBox` + clap; one 12-s results notification listing every pile.
5. *End game?* — Emeralds host vote (Reset / Keep / I'M SO DONE), **only when someone has ≥ 3 round wins**; Reset zeroes both scores.
6. *Recall piles* → fridge, buried → fridge, `currentMinScore`, round++, starter++; `checkWinCondition` on "End round"; empty "Change players" group with both spectator flags.

**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (shark.json's validator-approved hoisted copy of the enigma one, `"Everybody!"` literal in svc) → 5-card "Tutorial" group ending in `tutorial:false`; play-again vote and postGame winner notification from emeralds via willpower's hoisted form (`I'M SO DONE` / `Reset scores` literals kept in svc); `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` ×2 in `beforeLoopActions`; `visualSettings` palette (`#eaf3fb` / `#12263a` / `#2b6cb0`), zero per-action colours; every string in `strings.Default` (55 keys incl. `bannerImg`/`wallpaperImg`, vote targets + options, post-game copy, `typeNames` dict).

**Spectators** (roster open): `turnSpectatorToPlayerActions` = newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`, `setRole player`, score ← `currentMinScore`, both `showScore`s, `createVideoboxDecks` rebuilt (Rainbow Blackjack precedent), `changeLayout`. `turnPlayerToSpectatorActions` = players/numPlayers, `createVideoboxDecks`, `changeLayout`. Transitions only fire at the end-of-loop group, when every pile has already been recalled, so no cards are stranded.

## Deviations from the brief / spec, and things I could not verify

1. **Spoil threshold.** The spec line "4 Expired (after Ice cancels) = you're spoiled" is treated as a typo: with only 4 Expired in the deck and one card buried every round it could almost never trigger, making Expired meaningless. Implemented: **any uncancelled Expired (Expired > Ice) → spoiled, score 0**, which is the original game's rule plus the Ice cancel. One-line change in `gen_expired.py` (`mySpoiled` / `pSpoiled`) if you want a different threshold.
2. **Deck-size adjustment** is done by benching two Fresh cards into a hidden `bench` deck at round start (`numPlayers ≤ 3`) rather than per-count deck sets, so a roster change between rounds re-sizes the deck automatically without recreating decks.
3. **"You may look, nobody else may"** is delivered as a private notification (card image + tally) right after each take — the Not My Problem peek pattern — not via deck inspectors. `inspectDeck`/`inspectors` are only proven on widget decks in the repo, not on videobox decks, so I did not risk it. Engine caveat: spectators receive every notification, so a spectator can see everyone's takes.
4. **Reveal** uses `flipOverTopCard` on each videobox pile as the brief asked, which shows only the top card; the complete breakdown per player is in the results notification (header names the round winner(s)). If a full face-up spread is wanted, the cleanest route is a per-player face-up widget row — not built.
5. **Play-again vote cadence**: fires only at game point (someone ≥ 3 round wins). Between rounds the game auto-continues, so the host cannot end early except by leaving. If you prefer the Emeralds every-round vote, delete the `skip=` on the "End game?" group.
6. **AFK = pass** (`defaultSelect: "pass"`, 25 s; disconnected actors get 1 s). A player who never clicks simply sits out each round.
7. **Ties**: highest points wins; ties broken by Ice count (original rule); still tied → all tied players get a round win. If everyone is spoiled, nobody wins the round ("everyone's milk went bad").
8. **No hands** (all movement is deck→deck), so no `dealDeck`, `setImagesRow` or `showAllPlayersHands`; `postGameActions` keeps `hideAllPlayersHands` + winner notification + `endClip` but drops Emeralds' `setImagesRow` (the validator warns on a transparent spacer in a game without dealDeck).
9. `showScore`'s secondScore `format` ("($1) pts") is passed as a **cached** strings key rather than preset — the payload merge is universal, but no shipped game does this for `format` specifically.
10. Widget `dimensions [1,3]` with no `ratio` — three large decks; may want `ratio` or a 45 % → 40 % layout tweak after seeing it.
11. Unverified-in-engine but pattern-backed: `maxValue(getObjectValues(dict))`; `moveCards` videobox → custom deck with `facedown`; `createNotification` with `isAnnounceOnly` to a single recipient; `equals(clickedDeck, "fridge")` string compare on an SCWD result (shark does the same with cached deck names).

## Procedural gotchas hit (first game through the pipeline)

- **`python3` on this Mac is Homebrew's and has no Pillow.** `/usr/bin/python3` has Pillow 11.3 — run renderers with it. Everything else (validator, generators, push) is fine on plain `python3`.
- **The Bash hook denies heredocs and any `{` adjacent to a quote** (even inside a `python3 - <<EOF`). Write every script with the Write tool and run it by absolute path. Also: zsh treats a leading `=` in `echo =====` as an equals-expansion and errors — use `echo "-----"`.
- **Validator baseline on `new_games_2026/templates/*.json`**: those files have no sibling `<template>_cards.json`, so the createDeck-vs-cards check is silently skipped there; shark = 0 errors / 9 warnings. Never `tail` the output.
- **Validator nits worth pre-empting**: (a) transparent `setImagesRow` with no `dealDeck` warns — omit it in no-hand games; (b) `saveValueInCache` value params wrapped in `getCachedValue` warn — pass `type: cached`; (c) createCustomDeck used in SCWD via a cached deck list can't be traced, so set `public: true` on every widget deck.
- **The pre-created staging setup is a Shark copy** (name "Expired (WIP)", Shark banner/description/rules/tags). Pushing `raw` alone leaves Shark's storefront copy in place — send the describe PATCH (`name, banner, description, rules, tags, url`) too. Two partial PATCHes to `/api/setup/{id}` both returned 200 and re-GET matched.
- **Deck API**: `GET /api/deck` list, match on `script.name` (no `expired_cards` existed); `POST /api/deck {"script": …}` → 201 with `id`. Later edits must `PATCH /api/deck/5ccdd33c-…`, never POST again.
- **Cloudinary**: PNG upload returns a versioned `secure_url`; strip `/v\d+/`. Version-less URLs served the new bytes immediately (sha1 match) because these public_ids were new — replacements need the byte-perturb + `invalidate=true` dance from `ludio-cloudinary-assets.md` (the renderer already stamps a `rendered` tEXt chunk on every run).
- **Emeralds' postGame `winner`** is an engine-provided cache var (set from `playersWinCondition.winners`) — it is not saved anywhere in the JSON; don't "fix" that.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ — welcome, tutorial, 4-s round start, private take tally (announce-only), pass announce (announce-only), one results card per round.
- feedback_animatebox_empty_list → ✓ — winner animateBox carries `skip` when `roundWinners` is empty.
- feedback_showscore_usage → ✓ — main + secondScore set once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A — no playCards.
- feedback_adapted_game_win_condition → ✓ — `getPlayersWithMaxScore` + `playAgain` gate; the 3-win target only triggers the host vote.
- feedback_default_team_colors / game_naming → N-A / ✓ (rethemed "Expired").
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the game.
- feedback_card_game_required_setup → ✓ — widget decks public, `changeLayout VERTICAL`, player avatar is the card avatar; no hands so no image row.
- feedback_card_widget_defaults → deliberate — own pale "shelf" background instead of wood (fridge theme).
- feedback_getcardfield_vs_getobjectfield → ✓ — only `getObjectField` on `getDeckCards(...)` objects.
- feedback_card_json_required_fields / card_sets_format → ✓ — validator-clean.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ — score, role, lists, videobox decks, layout; no hands/one-off cards to deal.
- feedback_no_parallel_for_action_loops → ✓ — bare `[]` loop with `isActionLoop` set in the last group.
- feedback_posthandlers_and_duration → ✓ — no postHandlers; SCWD duration is the `allConnectedUsers` ifElse.
- feedback_widget_hide_around_votes → ✓ — removeWidget / restoreWidget around the play-again vote.
- feedback_select_central_widget_deck_result → ✓ — `getCachedObjectValue(lastActionResult, currentPlayer, default "pass")`.
- describe: required fields, fixed section names, no `<b>`, `icon.png`, square banner without text → ✓.

## How to play-test it (6 lines)

1. Open the staging setup with 3+ players (or bots); accept the tutorial once to check the 5 cards read well and that `tutorial:false` stops it replaying.
2. Round 1: confirm the widget shows Fridge (counter 15 for 2–3 players, 17 for 4+), Buried (1) and the PASS sign; the starter is highlighted with a 25-s prompt.
3. Click the fridge: your videobox counter goes up, everyone hears the flip, and only you get the "You took: …" card with the running tally; click PASS: everyone sees "X passes" and you get no more turns this round.
4. Let one player draw an Expired then an Ice — the private tally should flip from "you are spoiled" to safe; a player with Expired > Ice must show 0 pts at reveal.
5. Round end: top card of each pile flips, results card lists every pile, the winner gets +1 (big score) and everyone's carton points show as the small "N pts"; the next round rotates the starter and the fridge is back to full.
6. Reach 3 round wins: the Reset / Keep / I'M SO DONE vote appears; DONE ends with the winner card; mid-game, have a spectator join at a round boundary and check they get the lowest score and a videobox pile.
