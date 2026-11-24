# Ballpark — build status (2026-09-19)

Retheme of "Bigger or Smaller" (Fermi-quantity comparison). 2–40 players, 3 mins/round,
tags `trivia, filler, icebreaker`. Built from the `jackpot_genius` template's skeleton with
the standard kit taken verbatim from `templates/enigma.json` (tutorial mixVote) and
`templates/emeralds.json` (play-again vote, postGame winner).

## Where it is

| | |
|---|---|
| Staging setup | `5ae556af-b6dc-4d9e-a484-13345bd8c262` on https://ptr.ludio.gg (name now "Ballpark", was "Ballpark (WIP)") |
| Deck | none — no cards, no widget |
| Game JSON | `game_jsons/ballpark.json` — **0 errors / 0 warnings** (template baseline: 20 / 4, all WAW noise) |
| Describe JSON | `game_jsons/ballpark_describe.json` — 0 / 0 (template baseline 0 / 1) |
| Generator | `scripts/ballpark/gen_ballpark.py` (bank → game JSON), `gen_ballpark_assets.py` (art), `push_ballpark.py` (staging push + round-trip diff; snapshots in `scripts/ballpark/staging_snapshots/`) |
| Content bank | `new_games_2026/content/ballpark.json` — 567 items, 9 units (count 55, kg 39, km 54, m 51, people 113, per_year 76, percent 64, usd 53, years 62). All kept. No placeholder was needed: the real bank landed before the strings step. |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all describe fields equal |

Assets (Cloudinary `images/zee_games/ballpark/`, generated with Pillow, flat colour, no third-party art):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/ballpark/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/ballpark/wallpaper.jpg
- vote icons (black-path SVGs like `icons/like.svg`) — `.../ballpark/arrow_up.svg`, `.../ballpark/arrow_down.svg`

## Bundle decision: `dist`

Ballpark uses no `createCard` / `createCustomDeck` / `createGenericCardWidget` / `dealDeck`.
The pair is shown inside the vote itself — title "Bigger or smaller?", question
"Length of the Nile: 6,650 km. What about Length of the Amazon?" — and the reveal is a
`createNotification`. A 1×2 text-card widget would have cost a deck, a widget, and
`removeWidget`/`restoreWidget` around every vote (the widget squishes votes) for no gain, so
the describe `url` is `../setups/ludio-v1-engine-setup/dist/app.output.js`, not the template's
`dist_waw`. If Ankit prefers the two-card look, that is a `dist_cards` change plus a widget.

## What a round does

1. **Round init** — reset `eligibleUnits`, streak lists, the streak `secondScore` (all players, unconditionally).
2. **Find eligible units** (repeat over the 9 units) — a unit is eligible if it still has ≥ 12 unplayed items.
3. **Refill bank** (skipped unless nothing is eligible) — forget what was played; everything eligible again.
4. **Build chain** — random eligible unit, shuffle its remaining items, `chain` = 11 items, `fermiItem` = 12th, the
   rest go back to `pools[unit]`. `startClip` + a 5 s "Round N: Kilometres" notification.
5. **Pair** ×10 — `createVote` (target_poll, Bigger/Smaller with arrow icons, `oneClick`, 15 s, `get_all_votes`,
   results hidden until close). Grading: `answersVoters` → correct set; **equal values = everyone is right**.
   Sounds (success/failure to each set), +1 to correct, +1 to anyone reaching 3 in a row, +2 to anyone reaching 5,
   `secondScore` = exact streak ("🔥 3"), `animateBox` winner on the correct set, then the reveal notification:
   header "Length of the Amazon: 6,400 km", text "SMALLER than Length of the Nile at 6,650 km. 7 of 12 called it right."
6. **Fermi finale** — `createInput` type number, 20 s, private, everyone. **Fermi distances** (repeat over players)
   builds `|guess − truth|` per player; no guess → astronomically far. **Fermi result** — `minIndex` picks the
   winner (+3, animateBox, notification with the truth and their guess); "nobody guessed" is handled.
7. **Round end** caches `currentMinScore` → **End game?** (Emeralds host vote, `checkWinCondition`) → **Reset scores**
   (`skipCondition: !reset`) → **End clip** → **Change players** (both spectator flags, empty).

Streaks are kept as exact-length player lists `s1..s10` updated with an `intersect` cascade
(`s10 = correct ∩ s9 … s2 = correct ∩ s1; s1 = correct − (s2 ∪ … ∪ s10)`), so there is no
per-player loop in the hot path — the only loops are the 9-unit eligibility scan and the
finale's per-player distance loop (`numPlayers` iterations once per round, the Groupthink precedent).

## The bank in `strings.Default.ballparkBank`

Shape is **grouped by unit** (the engine has no list-filter selector, so the grouping has to be
pre-done):

```
"ballparkBank": { "km": [ {label, value, display, unit, source}, … ], "usd": [ … ], … }
```

`display` is the pre-formatted number with thousands separators and unit ("6,650 km", "$40,000",
"1,410,000,000 people", "0.301 kg", "59.1%") — the engine has no number formatter, so formatting is a
build step. The loop reads only `label` / `value` / `display`, and `ballparkBank` is never written
(a `pools` dict holds what is left per unit), so swapping the bank is `edit
new_games_2026/content/ballpark.json` → `python3 scripts/ballpark/gen_ballpark.py` → push, or a
direct edit of that strings key in the same shape. Units with < 12 items are dropped at build time
(a round needs 11 + the finale). `unitNames` / `unitHints` (strings) give the round header and the
finale's "in kilometres" hint per unit.

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format hoisted
  (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours dropped; 5 learner
  notifications + `tutorial:false`.
- Play-again: Emeralds vote with `playAgainTitle` / `playAgainQuestion` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; the `playAgain`/`reset` saveValueInCache left literal (validator parity).
- PostGame: Emeralds winner notification, format `fmtWinnerLine` + `winsWord`/`shareWinWord` hoisted; `endClip`.
- `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` ×2 (score + streak) in `beforeLoopActions`.
- Every player-facing string is in `strings.Default` (46 keys incl. `bannerImg`/`wallpaperImg`, the two vote
  target lists + options, `unitNames`, `unitHints`, `ballparkBank`). `visualSettings` = navy `#173F5F` /
  white / gold `#F6D55C`; no per-action colours anywhere.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer, players/numPlayers, setRole, `currentMinScore`,
  showScore ×2, `changeLayout ANNULUS`), `turnPlayerToSpectatorActions` (players/numPlayers, changeLayout),
  flags on the trailing empty "Change players" group. A late joiner is in no streak list and gets the
  streak display reset at the next Round init.

## Deviations / things I could not verify without a call

- **Number input result type.** `createInput type:number` — the Actions doc gives `{[id]: value}` but not
  whether the value arrives as a number or a string. The distance uses `subtract` / `lessThan`, which coerce
  in JS; if the engine type-checks instead, the Fermi distance loop is the first thing to break. Ankit: check
  that the finale names a winner and the "+3" lands.
- **Non-submitters in the finale.** The doc says a number input's default is 0, which would win any
  small-valued finale, so `defaultValue: -1` is set and anything negative is treated as "no guess". If the
  engine ignores `defaultValue` and omits non-submitters, `getCachedObjectValue`'s own default (-1) covers it.
- **Finale ties** go to the earliest player in `players` order (`minIndex`). Rare; not worth a second loop.
- **`getCachedObjectValue` with a computed `defaultValue`** (`pools[unit]` falling back to `ballparkBank[unit]`)
  — params can be computed generally, but this exact combination is not in a shipped game.
- **`setCachedObjectFieldValue` on `pools`** — the Emeralds `floor` pattern, applied to a dict created with
  `createDict([], [])`. The strings bank is never mutated, so even if the engine mutates in place a refill
  starts clean.
- **`sublist(start, end)` with a cached `end`** (`poolSize`) — Groupthink uses preset start/end; cached end
  is assumed fine.
- **Vote target icons** are our own SVGs (same black-path style as `icons/like.svg`) — check they tint.
- The pre-created staging copy carried Jackpot Genius's name "(WIP)", banner, `dist_waw` url and
  `played in teams` tag; the describe PATCH replaced name/banner/url/tags/rules/description as the brief
  says. `testData` (2 test players, role `player`) was left as is.
- No memory note written (the brief's deliverables are the files above); the parent can fold this in.

## Procedural gotchas for later builds

1. **Jackpot Genius is not a structural template.** It is a legacy WAW team game with no standard kit, no
   `strings`, no `visualSettings`, and 20/4 validator noise. The only reusable idea is `createInput
   type:number`. Take the kit straight from `enigma.json` / `emeralds.json` and target 0/0.
2. **No number formatter and no list filter in the engine.** Pre-format display strings and pre-group
   content at build time; consume with `getCachedObjectValue(..., defaultValue: <computed fallback>)`.
3. **Never write the strings bank object.** Keep consumption state in a separately created dict
   (`createDict([], [])`) so JS reference semantics can't deplete the pristine copy.
4. **Per-player "streak == n" without a loop:** exact-length player lists + an `intersect` cascade in one
   `saveValueInCache`, computed from longest to shortest so each step still reads the old neighbour.
5. **`createInput type:number` defaults non-submitters to 0** — always set a sentinel `defaultValue`.
6. **Validator nits that cost a rerun:** `selectElement(list, preset N)` → use `cached "list.N"`; action key
   order is `key, skipCondition, payload, …` (build actions with skip first); one `updateScore` should not
   list a player twice (split bonus awards into separate, usually-skipped actions).
7. **Sandbox:** the pre-hook denies `{`/`}` next to quotes even inside `python3 -c`, heredocs, `cd X &&`,
   and `$(…)`. Everything went through scratch `.py` files run by path. `/usr/bin/python3` has Pillow;
   `/opt/homebrew/bin/python3` does not.
8. **Push = one script** (`push_ballpark.py`): GET snapshot → PATCH `{"raw"}` → PATCH describe fields →
   GET → compare; the API needs no auth on ptr.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), 1 round-start, the reveal per pair (it is the payoff), 1 finale result, winner.
- feedback_animatebox_empty_list → ✓ both animateBox calls skip on an empty list.
- feedback_showscore_usage → ✓ once in beforeLoop (+ secondScore), re-called only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team (Groupthink's `#4EC1D0`).
- feedback_game_naming → ✓ rethemed to Ballpark; own copy, own art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` in the welcome, `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in "End clip" and postGame.
- feedback_staging_upload_method → ✓ open API PATCH (current default), round-trip verified.
- feedback_describe_required_fields → ✓ five keys, "Ballpark Overview", `2-40` both fields, `3 mins/round` = `timePerRound`.
- feedback_describe_popup_no_bold → ✓ none.
- feedback_end_of_round_three_option_vote → ✓ Emeralds verbatim (hoisted labels).
- feedback_spectator_to_player_checklist → ✓ scores (currentMinScore, cached at round end), roles, lists, layout; no cards.
- feedback_parallel_block_patterns / cards_vs_votes → ✓ no parallel blocks; a 2-option vote is the right widget.
- feedback_voteresult_shape → ✓ result read via `answersVoters` dict, never `voteResult.0` as a scalar.

## How to play-test (Ankit)

1. ptr → New call → "Ballpark" → 2+ players (bots fine) → Start. Expect the navy/gold welcome with the banner, then the host's tutorial mixVote.
2. Round 1 header should read "Round 1: <unit name>"; the first vote must show "<left label>: <formatted number>. What about <right label>?" with green-up / red-down buttons.
3. Vote; after 15 s (or once all voted) check the reveal shows the right item's number with separators, BIGGER/SMALLER, "N of M called it right", and that the next question's left item is the previous right item.
4. Get 3 in a row on one player: score should jump by 2 on the third (1 + streak bonus) and the camera's second score show "🔥 3"; a wrong call must reset it to "🔥 0".
5. Finale: type a number on one player and nothing on another; the closest should get +3 and the notification should name them with their guess — and a round where nobody types must say so without crashing.
6. Host "Keep scores" → round 2 should pick a (probably different) unit; "Reset scores" zeroes everyone; "I'M SO DONE" ends with the winner/share-the-win banner. Have a spectator join between rounds and confirm they arrive on the lowest score.

## Card UI rework (2026-09-27, Ankit's review) — pushed to staging, read-back MATCH

Supersedes the "Bundle decision: dist" section and steps 2–5 above: the describe `url` is now `dist_cards`.
- **Pair board** (`GenericCardWidget`, 4×4, cropped-wallpaper background, white labels): top row = spacer, BIGGER (green card), SMALLER (red card), spacer, all fixed for the whole game. Rows 2–4 = `bp_item_0..11`; chain item i sits in `bp_item_i`, so each pair is side by side, wrapping at row ends. Item 0 goes up with its number as the deck label when the round starts.
- **Per pair:** place the new card, highlight both item decks gold, 20 s "Is X bigger or smaller than Y (n)?" notification, then a 15 s multi-actor `selectCentralWidgetDeck` on the two buttons (`get_needed_votes` = numPlayers). After it: label the new deck with its number, the correct button(s) go green, sounds/points/streaks/animateBox, 3 s pause. **No reveal notification.**
- **Splitting the clicks** without a per-player loop: result `{voter: deck}` → `listByDictionary(values, {bigger:1, smaller:-1})` → `createDict(keys, those)` → `getObjectKeysWithPositiveValue`, then the same with the signs swapped for Smaller. This assumes getObjectKeys/getObjectValues come back in the same order.
- **Fermi:** remove the pair board, 45 s `createInput` (number), then a new board of n+1 decks: the quantity asked for (gold card, label "?" → the real answer) + one deck per player labelled with their name holding their guess ("No guess" if blank); up to 6 columns. The winner's deck goes green, +3, animateBox; the host clicks the answer to continue (30 s). **No result notification.**
- Round end: cards → `discard`, labels cleared. 58 decks created once in beforeLoop (16 board + 1 + 40 Fermi + discard). timePerRound 3 → 8.
- **Unverified in the engine:** `textColor` on selectCentralWidgetDeck; the key/value order assumption above; whether a double-click in a `get_needed_votes` click counts twice (it would end the click early).
- Pre-existing describe error: tag `trivia` is no longer in the validator's canonical tag list (same on the original).

## 2026-09-27 (second pass) — on staging, read-back MATCH
- Deck-level `enlargeOnHover` on every board deck (card-level alone did not enlarge).
- Fermi continue prompt names the host ("<name>, click the answer to continue.").
- **Bank: +437 more creative quantities** (batch `creative-2026-09-27` in the content file), for 1,004 items in total.
  New per unit: count 56, people 51, km 47, m 56, kg 45, usd 59, percent 55, years 45, per_year 23.
  - Every value was checked against the rendered Wikipedia page in `source` (a script fetched the page, matched
    the number in its usual spellings and printed the surrounding text). Each match was then read by hand;
    coincidental matches were kept only for facts that are certain, otherwise dropped.
  - New items whose value equals another item in the same unit were skipped (an equal pair is unanswerable).
  - per_year stays thin on creative items: most verifiable yearly figures are visitor counts.
  - Rubik's Cube arrangements are stored as a rounded 43 quintillion, because the exact value exceeds JS
    number precision and did not round-trip.
