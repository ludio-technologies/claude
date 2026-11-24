# Who Said That — build status (2026-09-19)

## 2026-09-30 review pass (Ankit) — pushed to staging, describe updated

The sections below predate this pass. Where they differ, this section wins.

- **No Reader.** Everyone reads, writes and guesses, and who goes first rotates (`players[gameLoopIndex % n]`).
  The play-again vote still comes every `players` rounds ("Everyone has gone first once…").
- **4–12 players.** The board is 3 columns wide, and 4 only at 12 players:
  4 → 2×2, 5–6 → 2×3, 7–9 → 3×3, 10–11 → 4×3, 12 → 3×4.
- **Answer cards:** `enlargeOnHover` is set on the slot decks and on every `createCard`. There is no
  `defaultValue` on the input. A player who times out still gets a "(left it blank)" card.
- **Layout:** `changeLayout` VERTICAL runs right before the `createInput`.
- **Round card:** "Round N", then "The prompt is: **…**" on one line.
- **Right or wrong guesses get no notifications.** Right: the success sound plays and the success animation
  shows on the guesser. Wrong: the failure sound plays and the `oops` animation shows on the wrong guesser.
  The last-one-standing card is gone too; that moment is now a clap plus the winner animation.
- **A matched answer stays on the board.** The old card goes to the off-board `discard`, and a copy is created
  in the same deck in teal (`#4ECDC4`) with dark text. The slot is labelled with the author's name.
- **Borders:** the author's camera gets a teal border. It is re-applied after every `removeAllHighlights`
  and cleared when the round ends. The turn border is now red `#D83232` (it was amber).
- **End of round:** the board stays up behind an untimed host `selectCentralWidgetDeck` (`pulse: false`),
  prompted "<host>, click the top-left card…".

Retheme of The Game of Things. 4–13 players, 4 mins/round, tags `icebreaker, creativity, filler`.
Everyone types an anonymous answer to a "Things…" prompt; the answers go on the board shuffled;
players take turns guessing who wrote what. Built from the `handshake` template's skeleton
(runtime `createCard` text cards in per-slot decks) with the standard kit from
`templates/enigma.json` (tutorial mixVote) and `templates/emeralds.json` (play-again vote,
postGame winner).

## Where it is

| | |
|---|---|
| Staging setup | `a45c5541-0d27-4f15-9695-d74223690d5f` on https://ptr.ludio.gg — name now **Who Said That** (was "Who Said That (WIP)", a Handshake copy) |
| Deck | **none** — answers are runtime `createCard` text cards (Handshake / Wisecrack pattern), so there is no `who_said_that_cards.json` and nothing under `/api/deck` |
| Game JSON | `game_jsons/who_said_that.json` — **0 errors / 0 warnings** (template baseline handshake.json: 0 / 2) |
| Describe JSON | `game_jsons/who_said_that_describe.json` — 0 / 0 (template baseline 0 / 1); url `dist_cards` |
| Generators | `scripts/who_said_that/gen_wst_assets.py` (Pillow art + Cloudinary), `gen_who_said_that.py` (bank + kit → game JSON), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET → diff; `--verify` for diff only; snapshots in `scripts/who_said_that/staging_snapshots/`) |
| Content bank | `new_games_2026/content/who_said_that.json` — 200 prompts (148 spice 1, 52 spice 2), all loaded into `strings.Default.promptBank` as `{prompt, spice}` objects; `spice` is kept so a family filter can drop spice 2 later |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/who_said_that/`, Pillow, flat colour, no third-party art; every URL
version-less and sha1-verified against both the versioned and version-less URL):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/who_said_that/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/who_said_that/wallpaper.jpg
- board (central-widget background) 1600×900 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/who_said_that/board.jpg

Play: `https://ptr.ludio.gg/?setup=a45c5541-0d27-4f15-9695-d74223690d5f` (not opened by me — no live test, per brief).

## What a round does

1. **Round setup** — Reader = `players[gameLoopIndex % numPlayers]` (rotates); the working `prompts` list is
   refilled from `promptBank` when empty, shuffled, and its head popped by index (`sublist(1, n)`); `slotDecks` =
   first `numPlayers` of the 13 pre-created `slot_N` decks; `unmatched = players`, `guessers = players − Reader`,
   `active = nextPlayer(players, Reader)`. `startClip`, then a 6-s "Round N: X is the Reader" card with the prompt.
2. **Write answers** — `createInput` (text, private, 60 s, `get_all_values`, reminder + one music track), result →
   `answers` dict. Non-submitters get the `noAnswerText` placeholder ("(left it blank)").
3. **Build board** — `shuffledAuthors = shuffleList(players)` (slot i ↔ author i); `changeLayout` HIGHLIGHT/VERTICAL
   50; `createGenericCardWidget` with `dimensions = widgetDims[numPlayers]` (1×4 … 3×5) on the indigo board; slots
   labelled "1".."N".
4. **Populate board** (repeat numPlayers) — one `createCard` per slot (cream card, dark text, font 10 %, ratio 1.6),
   "place" sound and a 1-s beat between cards.
5. **Reader reads aloud** — the Reader is highlighted and gets a `selectCentralWidgetDeck` over all slots:
   "read every answer aloud… when you're done click any card" (150 s, 1 s if disconnected, default = slot 1).
6. **Guessing loop** (bare `[]` list, `isActionLoop` = more than one answer left):
   - *Pick an answer* — `activeSlot` = the guesser's own card, `clickable = remaining − own`, `guessTargets =
     unmatched − self`; highlight the guesser; `selectCentralWidgetDeck` on `clickable` (45 s / 1 s, default =
     first clickable); resolve `pickedSlot → pickedAuthor` via the parallel `slotDecks`/`shuffledAuthors` lists;
     highlight the picked deck.
   - *Guess the author* — `createCardVote` (board stays visible) actor = guesser, targets = `guessTargets`,
     question quotes the picked answer, 30 s / 1 s; `guess = selectElement(append(voteResult, random target), 0)`
     so a timeout still yields a legal guess; `correct = equals(guess, pickedAuthor)`.
   - *Correct* — author leaves `unmatched` and `guessers`, slot leaves `remainingSlots`; +1 to the guesser; card
     `moveCards` → `discard`; the empty slot is relabelled with the author's name; success sound + `animateBox`;
     4-s card ("X got it! A wrote '…'. +1 point for X, who goes again." — or without "goes again" when that was
     the last guess). Same player stays active.
   - *Wrong* — `active = nextPlayer(guessers, active)`; failure sound; 4-s "Nope! G did not write '…'. Play passes
     to N."
   - *Next guess* — clear highlights, `isActionLoop = remainingSlots > 1`.
7. **Last one standing** — the single remaining slot's author gets +2, clap + `animateBox` winner, 6-s card, slot
   relabelled.
8. **Cleanup** (all slots → discard, `removeWidget`, `currentMinScore`) → **End game?** (Emeralds host vote,
   `checkWinCondition`) → **Reset scores** (`skip: !reset`) → **End clip** → **Change players** (both spectator
   flags, empty).

Scoring: +1 per correct guess, +2 for the last unmatched author. Most points wins; ties share.

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format hoisted
  (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours dropped; 5 learner
  cards + `tutorial:false`. Welcome notification uses the host `formatString` (`fmtTeachMoment`), duration 8.
- Play-again: Emeralds vote with `playAgainTitle` / `playAgainQuestion` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; the `playAgain`/`reset` saveValueInCache left literal (validator parity).
- PostGame: Emeralds winner notification with `fmtWinnerLine` + `winsWord`/`shareWinWord` hoisted; `endClip`.
- `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` in `beforeLoopActions`.
- Every player-facing string is in `strings.Default` (43 keys incl. `bannerImg`/`wallpaperImg`, both vote target
  lists + options, `slotLabels`, `noAnswerText`, `promptBank`). `visualSettings` = indigo `#2D2A4A` / white /
  amber `#FFB84D`; zero per-action colours. No strings key is ever written (`prompts` is the working copy).
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`,
  `setRole player`, score ← `currentMinScore` cached at Cleanup, `showScore`, `changeLayout`);
  `turnPlayerToSpectatorActions` (players/numPlayers, `changeLayout`); flags on the trailing empty "Change players"
  group. `slotDecks`, labels and all per-round lists are rebuilt at Round setup, so a roster change between rounds
  needs nothing else; all 13 slot decks exist from the start (maxPlayers = 13).

## Deviations from the brief / spec, and things I could not verify without a call

1. **The Reader writes an answer but does not guess** (original Game of Things rule; the brief says "starting
   left of the Reader" and leaves it there). Their answer is on the board and can be guessed, and they can be
   the last one standing. One-line change in `gen_who_said_that.py` (`guessers = players` instead of
   `players − readerList`) if Ankit wants the Reader guessing too.
2. **A matched author is out of the guessing for the round** (original rule; the brief only says the author is
   removed from the targets). It is what makes "pass left" and the loop terminate cleanly: `guessers` shrinks with
   `unmatched`.
3. **A guesser cannot click their own answer** — their slot is removed from the clickable decks (we know it from
   `shuffledAuthors`). With two answers left this makes the last guess a give-away, exactly as in the board game.
4. **Reading gate** is a `selectCentralWidgetDeck` for the Reader ("read aloud, then click any card"), not a timed
   pause — a notification would cover the board while they read. Its clicked card is ignored.
5. **Matched answers leave the board** (`moveCards` → `discard`, per the brief) and the empty slot is relabelled
   with the author's name, so the board doubles as a "who's already out" list. `discard` simply accumulates across
   rounds (never displayed).
6. **AFK handling**: no answer → placeholder card "(left it blank)" (players then guess who left it blank); no
   click → first clickable slot / random legal target; disconnected actors get 1-s timers throughout.
7. **Wrong-guess feedback names the guessed player** ("G did not write that") — this is information (G's answer is
   still somewhere else on the board); it matches the table game, where a wrong guess is public.
8. **Play-again vote fires after every round** (Emeralds cadence) since a round is self-contained.
9. Engine points not proven by a shipped game (all pattern-backed, none flagged by the validator):
   - `createCardVote` result read as `lastActionResult.voteResult` then `selectElement(append(voteResult, fallback), 0)`
     — Spy Noir reads `voteResult.0` after saving; the `selectElement` form is the voteResult-shape workaround from
     memory. If `guess` ever arrives as a one-element list, `equals(guess, pickedAuthor)` would misfire — Ankit:
     check that a correct guess is scored as correct.
   - `createInput.defaultValue` passed as a **cached** strings key (`noAnswerText`); Ballpark uses preset, Blank in
     4 Words computed. The payload merge is universal, so cached should be fine.
   - `getCachedObjectValue(lastActionResult, active, defaultValue: cached "clickable.0")` — a dotted cached ref as a
     `defaultValue` (Expired used a preset default).
   - `sublist(prompts, 1, promptCount)` with a cached `end` (Ballpark/Handshake precedent) to pop the prompt by
     index — prompt items are objects, so I avoided `listsSubtract` on them (identity may not survive the cache).
   - `setDeckLabels` with `labels = sublist(slotLabels, 0, numPlayers)` over a strings list.
   - The 13 slot decks are created in `beforeLoopActions` and the widget only lists the first `numPlayers` of them
     each round (Handshake creates its per-player decks in the loop with `recreateDecks`; pre-creating avoids that
     machinery).
10. The pre-created staging copy carried Handshake's name "(WIP)", banner, description, rules and tags; the describe
    PATCH replaced name/banner/description/rules/tags/url. `testData` (7 test players, Avalon role settings copied
    from the template) was left as is.
11. No memory note written (the brief's deliverables are the files above); the parent can fold this in.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), one 6-s round card, one 4-s card per guess
  (the reveal is the payoff), one 6-s last-standing card, winner. No score notifications — scores are on cameras.
- feedback_animatebox_empty_list → ✓ `activeList` / `lastAuthorList` are always one player (never empty).
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards / hands.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed to Who Said That; own prompts, own copy, own art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in "End clip" and postGame.
- feedback_card_game_required_setup → ✓ every widget deck `public:true`, `changeLayout HIGHLIGHT/VERTICAL`, standard avatar; no hands so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate — own indigo board instead of wood so the cream cards pop.
- feedback_getcardfield_vs_getobjectfield → ✓ neither used (answers are read from the `answers` dict, not from cards).
- feedback_cards_vs_votes → ✓ up to 13 answers → cards (`selectCentralWidgetDeck`); pick-a-player → `createCardVote` so the board stays visible (validator's recommended replacement for remove/vote/restore).
- feedback_widget_hide_around_votes → ✓ the only `createVote` (play-again) runs after `removeWidget`; the `createInput` runs before the widget exists each round.
- feedback_select_central_widget_deck_result → ✓ `getCachedObjectValue(lastActionResult, actor, default)`.
- feedback_voteresult_shape → ✓ `selectElement` over the saved `voteResult` list, never the dotted `.0` shorthand.
- feedback_no_parallel_for_action_loops → ✓ bare `[]` loop with `isActionLoop` set in its last group.
- feedback_posthandlers_and_duration → ✓ no postHandlers; every timed single-actor action uses the `allConnectedUsers` ifElse duration.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score (`currentMinScore` cached at Cleanup), role, lists, layout; no cards/one-off deals.
- feedback_parallel_block_patterns → N-A no parallel blocks.
- describe: five keys, "Who Said That Overview", `4-13` both fields, `4 mins/round` = `timePerRound`, fixed section names, `icon.png`, no `<b>`, tags from the live set → ✓.
- staging upload → ✓ open API PATCH, round-trip verified byte-for-byte.

## How to play-test it (Ankit)

1. ptr → New call → "Who Said That" → 4+ players (bots fine) → Start. Expect the indigo/amber welcome with the
   speech-bubble banner, then the host's Everybody!/Nobody! tutorial mixVote; accept it once and check the 5 cards
   read well and do not replay in round 2.
2. Round 1: the 6-s card names the Reader and shows a "Things…" prompt; everyone gets a private 60-s text box with
   the prompt in the question. Leave one player blank — their card must read "(left it blank)".
3. After the input: the board appears (1×4 for 4 players, 2×3 for 6…) with slots labelled 1..N, cream cards
   dropping in one per second with a sound, in an order that is NOT the player order. The Reader is highlighted
   with the "read aloud, then click any card" prompt; clicking any card must start the guessing with the player
   to the Reader's left.
4. Guessing: the active player's own answer must not be clickable; after clicking an answer it highlights amber
   and the camera vote appears with the answer quoted and only unmatched, non-self players votable. Correct →
   +1 on the camera, card vanishes, slot label becomes the author's name, "goes again"; wrong → "Play passes to
   <left neighbour>" and the highlight moves. A matched player must never get a turn again that round.
5. Let the round run down to one answer: its author gets +2 with the clap/animation card, then the board is
   removed and the host sees Reset / Keep / I'M SO DONE. Time out a pick and a camera vote to confirm the
   fallbacks (first clickable slot / random legal player) keep the loop moving.
6. "Keep scores" → round 2 must rotate the Reader and show a different prompt; "I'M SO DONE" ends with the
   winner / share-the-win banner. Between rounds, have a spectator join and confirm they arrive on the lowest
   score, get a slot in the next round, and that a player leaving shrinks the board.
