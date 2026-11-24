# Hot Take — build status (2026-09-20)

Retheme of Outlandish (Rabble). 3–12 players, 3 mins/round, tags `icebreaker, creativity, filler`.
One player takes the hot seat and answers an outrageous question out loud for 60 s; everyone else
hands out 0–2 award cards (title + 1–6 points) from a secret hand of five; the speaker scores the
points. Built from the wave-1 `who_said_that` skeleton (runtime text card on a widget, DSL, kit and
hoisting) with real award cards from a deck (`hot_take_cards`) instead of runtime cards, and the
standard kit from `templates/enigma.json` (tutorial mixVote) and `templates/emeralds.json`
(play-again vote, postGame winner).

## Where it is

| | |
|---|---|
| Staging setup | `58f582c2-6ace-44e9-8831-5af890026962` on https://ptr.ludio.gg — name now **Hot Take** (was "Hot Take (WIP)", a Who Said That copy) |
| Deck | `hot_take_cards` → **`176884a4-70fb-4ced-851f-bfa34f287d26`** (POST 201, first and only copy; id also in `scripts/hot_take/deck_id.txt`, so a re-run PATCHes). 90 cards = 45 titles × 2 copies, set `all` |
| Game JSON | `game_jsons/hot_take.json` — **0 errors / 0 warnings** (template baseline who_said_that.json: 0 / 0) |
| Cards JSON | `game_jsons/hot_take_cards.json` — 0 / 0 |
| Describe JSON | `game_jsons/hot_take_describe.json` — 0 / 0; url `dist_cards` |
| Generators | `scripts/hot_take/gen_hot_take_images.py` (Pillow art + Cloudinary, `--local --sheet` for a contact sheet), `gen_hot_take_cards.py` (bank awards → deck), `gen_hot_take.py` (bank + kit → game JSON), `push_staging.py` (snapshot → deck POST/PATCH → PATCH raw → PATCH describe → re-GET → diff; `--verify` for diff only; snapshots in `scripts/hot_take/staging_snapshots/`) |
| Content bank | `new_games_2026/content/hot_take.json` — 150 questions loaded into `strings.Default.hotTakeBank` as `{question}` objects; the 45 `awards` become the deck (title = `label`, `points`, `weight` = points). The bank was complete; nothing was written by me |
| Push | POST deck 201 + round-trip MATCH; PATCH raw 200; PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/hot_take/`, Pillow, flat colour, no third-party art; every URL
version-less and sha1-verified against both the versioned and version-less URL, 0 stale of 49):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/hot_take/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/hot_take/wallpaper.jpg
- board (central-widget background) 1600×900 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/hot_take/board.jpg
- cardback 600×840 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/hot_take/cardback.png
- award faces 600×840 ×45 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/hot_take/award_01.png … `award_45.png` (title in Arial Black, auto-sized to ≤ 4 lines; points badge colour-coded teal 1–2 / orange 3–4 / red 5–6)

Play: `https://ptr.ludio.gg/?setup=58f582c2-6ace-44e9-8831-5af890026962` (not opened by me — no live test, per brief).

## What a round does

0. **Before the loop** — `changeBackground`, init vars, host, welcome (host `formatString`), tutorial mixVote,
   `createDeck hot_take_cards set all customName draw`, custom decks `question` / `used_questions` / `discard`,
   `createVideoboxDecks` (cardback), shuffle, **deal 5 awards to everyone** (`weight asc` = cheapest left),
   `showAllPlayersHands`, transparent `setImagesRow` (230), `changeLayout` HIGHLIGHT/VERTICAL 45, `showScore`.
1. **Tutorial** (learners only, 5 cards, `tutorial:false`) → **Board** (gameLoopIndex 0 only): a `[1,1]` widget
   holding the `question` deck on the plum board, labelled "The question".
2. **Recycle awards** — skipped unless `draw < 2 × numPlayers` AND the discard is non-empty: `moveCards discard → draw`,
   `shuffleDeck`. **Refill hands** (repeat numPlayers) — deficit top-up: `qnt = min(max(5 − hand, 0), draw)`, `dealDeck`
   skipped when 0. This also seeds a player who joined between rounds.
3. **Round setup** — Responder = `players[gameLoopIndex % numPlayers]`; `judges = players − responder`; the working
   `questions` list is refilled from `hotTakeBank` when empty, shuffled, head popped by index; `startClip`; the old
   question card moves to `used_questions`; `createCard` of the question into the widget (cream, 6 % font); the
   Responder is highlighted flame; 7-s "Round N: X is in the hot seat" card quoting the question.
   **Judge decks** (repeat numJudges) precomputes `judgeDecks` (`videobox_<id>`) and `judgeDurations`
   (25 s, or 1 s if disconnected) so the parallel block below writes nothing to cache.
4. **Hot seat** — `removeWidget`, then a one-button `createVote` (type target_poll, target **I'VE SAID MY PIECE**,
   actor = Responder, 60 s / 1 s if disconnected, `oneClick`) whose question repeats the prompt — the whole table sees
   the countdown (Contrarian/Lexicon "GUESSED!" pattern); the Responder clicks to end early. `restoreWidget`.
5. **Awards cue** (one reminder sound to the judges) → **Give awards** — smart-parallel `playCards` per judge
   (`minCards 0, maxCards 2`, `playable availableCards`, actor/target/duration read by `spaIndex`): each judge plays
   0–2 award cards from their hand to **their own videobox deck**, so who gave what is visible on cameras as it
   happens. Timeout with nothing selected = nothing given (no postHandler).
6. **Tally** (repeat numJudges, sequential) — `getDeckCards(videobox_<judge>)` → titles (`label`) and points
   (`points`, summed with an appended 0 so an empty pile is 0); `roundPoints += givenPoints`; recap line
   "<b>Judge</b>: Title, Title (+n)" or "<b>Judge</b>: nothing"; the judge's cards `moveCards` → the **Responder's
   videobox pile** (skipped when empty).
7. **Reveal** — `updateScore` Responder += roundPoints; `animateBox` success (skipped at 0); 10-s card
   "X scores N point(s)!" with the who-gave-what recap, or "Tough crowd…" at 0, with the clap sound.
8. **Round end** — Responder's pile → `discard`, `removeAllHighlights`, `currentMinScore` cached.
9. **End of lap?** — only when `(gameLoopIndex + 1) % numPlayers == 0` (everyone has been Responder once):
   `removeWidget` → Emeralds host vote ("Everyone has had a turn in the hot seat. Another lap?") → `restoreWidget`.
   Then **Reset scores** (`skip: !reset`), **Check win** (`checkWinCondition`), **End clip**, **Change players**
   (both spectator flags, empty).

Scoring: the Responder scores the points on every award received (1–6 each, up to 2 per judge). Most points wins;
ties share.

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format hoisted
  (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours dropped; 5 learner cards
  (the awards card shows the cardback image) + `tutorial:false`. Welcome uses the host `formatString`
  (`fmtTeachMoment`), duration 8.
- Play-again: Emeralds vote with `playAgainTitle` / `playAgainQuestion` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; its `playAgain`/`reset` saveValueInCache left literal (validator parity).
- PostGame: `hideAllPlayersHands`, Emeralds winner notification with `fmtWinnerLine` + `winsWord`/`shareWinWord`
  hoisted, `endClip`.
- `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` in `beforeLoopActions`.
- Every player-facing string is in `strings.Default` (43 keys incl. `bannerImg`/`wallpaperImg`, all three vote target
  lists + options — tutorial, hot-seat **I'VE SAID MY PIECE**, play-again — the widget label, the playCards prompt,
  recap/reveal formats, `hotTakeBank`). `visualSettings` = plum `#2A1520` / white / flame `#FF7A3D` +
  `increaseHandHeight` + wood `cardHandBackgroundImage`; zero per-action colours. No strings key is ever written
  (`questions` is the working copy).
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`,
  `setRole player`, score ← `currentMinScore` cached at Round end, `showScore`, `createVideoboxDecks` for the
  refreshed list, `changeLayout`; their hand comes from the next round's deficit refill — no explicit deal, per the
  over-deal note); `turnPlayerToSpectatorActions` (`recallCards oldPlayer → discard`, players/numPlayers,
  `changeLayout`); flags on the trailing empty "Change players" group. Responder/judges/judge decks are rebuilt every
  round from `players`.

## Deviations from the brief / spec, and things I could not verify without a call

1. **Awards are real cards from a deck, given with `playCards`** (the brief allowed either a createVote over the
   hand's titles or cards — I chose cards). Hands are dealt/topped up to 5 with `dealDeck`; judges play 0–2 to their
   own videobox; the Tally loop moves them to the Responder. The award bank is therefore in `hot_take_cards.json`,
   not duplicated in `strings` (no `awardBank` key — say if you want one for a variant).
2. **Award phase is 25 s, not 20** — a multi-card `playCards` needs a click per card plus a confirm; judges have
   already had the 60-s answer to decide. One constant (`AWARD_SECONDS`) in `gen_hot_take.py`.
3. **Play-again vote fires once per lap** (after everyone has been Responder), not after every 3-minute round.
   "Three turns each" is not enforced — the host decides when to stop; the tutorial/rulebook say so.
4. **Hands are secret** (original rule: "look at your awards, but keep them secret") — no `showHand` to others,
   but `showAllPlayersHands` keeps each player's own hand panel open (validator UX default). The Responder keeps their
   hand and cannot award themselves.
5. **The hot-seat timer hides the widget** for its 60 s (a createVote squishes the widget), so the question lives in
   the vote text during the talk and returns to the board for the award phase.
6. **Who-gave-what is visible live**: given cards sit face-up on each judge's camera during the award phase, then
   stack on the Responder's camera until round end. The reveal card repeats it as text.
7. **AFK / disconnect**: no click in the hot seat → the 60 s simply run out; a judge who does not confirm gives
   nothing; disconnected actors get 1-s timers (both computed in the Judge decks precompute).
8. Engine points not proven by a shipped game (all pattern-backed, none flagged by the validator) — **please check
   these first on staging**:
   - smart-parallel `playCards` with **`minCards: 0, maxCards: 2`** and `actor`/`target`/`duration` picked by
     `spaIndex` (Pageant's "Final Discard" is parallel playCards with fixed 2/2; Paperback ships `minCards 0 /
     maxCards 2`). Timeout with nothing selected is assumed to play nothing.
   - `getDeckCards("videobox_<id>")` returning card objects that carry the deck-JSON fields `label` and `points`
     (Expired reads fields off `getDeckCards` on custom decks; videobox decks assumed identical), and
     `sumAllElementsList` over those numbers.
   - `moveCards type: deck` with **cached** `from`/`to` naming two videobox decks (Expired moves videobox → fridge
     with a computed `from`).
   - `dealDeck` with a **cached** `qnt` (Not My Problem passes a computed one).
   - `createVote` (single target, one actor) shown to every player with its countdown — the Contrarian/Lexicon
     "GUESSED!" 300-s vote is the prod precedent; if non-actors don't see it, the fallback is `actors: players`
     with `terminationCondition: get_needed_votes` / `neededVotes: 1`.
   - `createVideoboxDecks` re-run in the spectator transition with the full player list (Braggart does this).
   - Inherited from Who Said That (unverified there too): `sublist(list, 1, count)` with a cached `end` to pop the
     question by index; a `setDeckLabel` whose `label` is a strings key.
9. The pre-created staging copy carried Who Said That's name "(WIP)", banner, description, rules and tags; the
   describe PATCH replaced name/banner/description/rules/tags/url. `testData` (7 test players, Avalon role settings
   copied down the template chain) was left as is.
10. No memory note written (the brief's deliverables are the files above); the parent can fold this in.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), one 7-s round card, one 10-s reveal
  (the payoff), winner. Score is on the cameras; the question is on the board.
- feedback_animatebox_empty_list → ✓ `responderList` is always one player; skipped at 0 points.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ `playable: availableCards`; any award may be given, so no include/exclude.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed to Hot Take; own questions, own award titles, own copy, own art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in "End clip" and postGame.
- feedback_card_game_required_setup → ✓ `createDeck` imports the store deck (`customName draw`), every invented deck is
  `createCustomDeck public:true`, transparent `setImagesRow` 230 + `increaseHandHeight`, `showAllPlayersHands` after
  the deal, `changeLayout` HIGHLIGHT/VERTICAL, standard avatar.
- feedback_card_widget_defaults → ✓ wood `cardHandBackgroundImage`; the widget uses the game's own plum board.
- feedback_card_json_required_fields / feedback_card_sets_format → ✓ name/label/image on all 90; `sets.all` is a
  `{name: 1}` dict; validator 0/0.
- feedback_getcardfield_vs_getobjectfield → ✓ neither used; card fields are read with `getObjectFieldList` over
  `getDeckCards` objects.
- feedback_deck_vs_hand_movement → ✓ `dealDeck` deck→hand, `playCards` hand→videobox deck, `moveCards type deck`
  videobox→videobox→discard→draw, `recallCards` hand→discard (leaver).
- feedback_cards_vs_votes → ✓ 5 distinct awards per judge → cards; the only votes are the tutorial, the one-button
  hot-seat timer and play-again.
- feedback_widget_hide_around_votes → ✓ both createVotes are wrapped in `removeWidget`/`restoreWidget`.
- feedback_parallel_block_patterns / feedback_parallel_precompute_pattern → ✓ one smart block, no group-level skip,
  nothing written inside it; per-judge deck names and durations precomputed in a sequential repeat.
- feedback_posthandlers_and_duration → ✓ no postHandlers (minCards 0 makes a timeout harmless); every timed
  single-actor action has the connected/1-s duration.
- feedback_no_parallel_for_action_loops → N-A no `[]` loops.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only, once per lap.
- feedback_spectator_to_player_checklist → ✓ score (`currentMinScore` cached at Round end), role, lists, videobox
  deck, layout; hand via the round-start deficit refill (no double deal).
- feedback_ludio_string_linebreaks / feedback_no_html_in_question → ✓ `<b>`/`<br/>` only in notification text; vote
  questions and the playCards prompt are plain.
- describe: five keys, "Hot Take Overview", `3-12` both fields, `3 mins/round` = `timePerRound`, fixed section names,
  `icon.png`, no `<b>`, tags from the live set → ✓.
- staging upload → ✓ open API: deck POST 201 (single copy, round-trip MATCH), raw + describe PATCH 200, re-GET
  byte-for-byte.

## How to play-test it (Ankit)

1. ptr → New call → "Hot Take" → 3+ players (bots fine) → Start. Expect the plum/flame welcome with the flame
   banner, then the host's Everybody!/Nobody! tutorial mixVote; accept it once and check the 5 cards read well (the
   third shows the cardback) and do not replay in round 2. Everyone should already hold 5 award cards, sorted cheap → dear.
2. Round 1: the 7-s card names the Responder and quotes the question; the board shows the question as a cream text
   card labelled "The question". Then the board hides and a **Hot seat** vote with the question and a 60-s countdown
   appears — confirm every player (not just the Responder) sees it, and that the Responder's **I'VE SAID MY PIECE**
   ends it early and brings the board back.
3. Award phase: each non-Responder gets "Give X up to two awards - or none…" with their hand; give two on one
   player, one on another, none on a third (let it time out). The given cards must appear face-up on each giver's
   camera at once; the Responder's hand must NOT be prompted.
4. Reveal: the given cards stack onto the Responder's camera, the score on their camera rises by the exact sum of
   the badge numbers, and the 10-s card lists every judge — "Name: Title, Title (+n)" or "Name: nothing". Then the
   pile clears. Also test a round where nobody gives anything: "Tough crowd…" and no score change.
5. Next round: everyone is back to 5 cards (givers drew), the hot seat moved to the next player, a different
   question card replaced the old one. After the last player of the lap, the host sees Reset / Keep / I'M SO DONE;
   "Keep scores" starts lap 2 with the same rotation; "I'M SO DONE" ends with the winner / share-the-win banner and
   hands hidden.
6. Between rounds, have a spectator join (arrives on the lowest score, gets a videobox deck, is dealt 5 at the next
   round start and judges normally) and a player leave (their cards go to the discard, rotation shrinks). To see the
   recycle, play enough rounds with 3 players that the draw pile drops under 6 — the discard must shuffle back in
   and hands still refill.
