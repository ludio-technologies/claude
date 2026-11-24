# Turing Test — build status (2026-09-19)

Retheme of Bot or Not (Rabble). 4–10 players, 3 mins/round, tags `social deduction, icebreaker, filler`.
The Guesser rotates; everyone else sees a secret code 1–10 and a scale prompt and types a real example that
hints at it; one hidden Android (two at 8+) lies. The Guesser clicks a number on the board; wrong → reveal,
argue, vote for the Android. Built from `templates/lexicon.json` (prod) for the round shape — per-round
`setRole` + `showFakeRole`, the con-artist reveal, `strings`/`visualSettings` hoisting — with Who Said That's
row-of-`createCard`-answers board and the standard kit from `templates/enigma.json` (tutorial mixVote) and
`templates/emeralds.json` (play-again vote, postGame winner).

## Where it is

| | |
|---|---|
| Staging setup | `ab5b37c8-576e-49ed-a4ab-97f5d2447081` on https://ptr.ludio.gg — name now **Turing Test** (was "Turing Test (WIP)", a Lexicon copy), type FULL |
| Deck | **none** — the ten number cards are `createCard` image cards (`cardImage`, Frantic pattern) made once in `beforeLoopActions`; the answers are runtime `createCard` text cards (Who Said That). No `turing_test_cards.json`, nothing on `/api/deck` (verified: no `turing*` rows) |
| Game JSON | `game_jsons/turing_test.json` — **0 errors / 0 warnings** (template baseline lexicon.json: 2 / 7) |
| Describe JSON | `game_jsons/turing_test_describe.json` — 0 / 0 (template baseline 0 / 0); url **`dist_cards`** (the answers and the 1–10 scale live in a `GenericCardWidget`, so the cards bundle is required) |
| Generators | `scripts/turing_test/gen_turing_test_assets.py` (Pillow art + Cloudinary, sha1-verified, contact sheet), `gen_turing_test.py` (bank + kit → game JSON), `check_turing_test.py` (orphan strings / literal-copy / image-alias check), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET → diff; `--verify` for diff only; snapshots in `scripts/turing_test/staging_snapshots/`) |
| Content bank | `new_games_2026/content/turing_test.json` — the **real bank (160 `{prompt, low, high}` items) landed from the parallel content writer mid-build** and replaced my 80-item starter; the shipped game is generated from the 160. Loaded verbatim into `strings.Default.promptBank`; a working copy `prompts` is shuffled, popped by index and refilled when empty (the bank itself is never written) |
| Push | PATCH raw 200, PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/turing_test/`, Pillow, flat colour, no third-party art; every URL version-less
and sha1-verified against both the versioned and version-less URL; contact sheet checked by eye):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/turing_test/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/turing_test/wallpaper.jpg
- board 1600×900 (widget background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/turing_test/board.jpg
- human / android / guesser 600×600 (role avatars + briefing images) — `.../turing_test/human.png`, `.../android.png`, `.../guesser.png`
- n1 … n10 800×500 (the clickable scale cards; a cyan rail fills with the number, 10 is amber) — `.../turing_test/n1.png` … `n10.png`

Play: `https://ptr.ludio.gg/?setup=ab5b37c8-576e-49ed-a4ab-97f5d2447081` (not opened by me — no live test, per brief).

## What a round does

1. **Round setup** — `guesser = players[gameLoopIndex % numPlayers]`; `androidCount = numPlayers ≥ 8 ? 2 : 1`;
   `androids = randomElementsList(players, androidCount)` (**drawn from everyone, the Guesser included**);
   `humans = players − androids`; `answerers = players − guesser`; `code = randomElement([1..10])`,
   `codeDeck = numberDecks[code − 1]`; prompt popped from the working `prompts` list (refilled from `promptBank`
   when empty). `setRole` human → all, guesser, android; `showFakeRole` human to all, guesser to all, android to
   the androids only (Lexicon). `startClip`, then a 7-s card: "Round N: X is the Guesser", the scale with its
   1/10 anchors, "One of you is an Android" / "Two of you are Androids".
2. **Prepare briefings** (repeat numPlayers) — per-index dicts `briefHeaders` / `briefTexts` / `briefImages`
   (guesser / guesser-and-android / human / android copy; human and android texts carry the code).
3. **Briefings** (smart parallel, one private 10-s card per player, nothing written inside the block).
4. **Write examples** — `createInput` to the answerers only (`private`, 45 s, `get_all_values`, reminder +
   one music track); the question repeats the code and the scale; non-submitters get "(said nothing)".
5. **Build board** — `changeLayout` HIGHLIGHT/VERTICAL 50; `createGenericCardWidget` `[3,5]` (4–6 players) or
   `[4,5]` (7–10): rows 1–2 are the number cards 1–5 / 6–10, the rows below are the answer slots labelled with the
   author's name. The code's number deck gets the label **THE CODE** with `labelInspectors = answerers`
   (Concealment / Party Crasher trick) so every answerer sees it all round and the Guesser does not.
6. **Populate board** (repeat numAnswerers) — one cream text card per answerer (font 11 %, ratio 1.6,
   `enlargeOnHover`), "place" sound, 1-s beat.
7. **Guess** — the Guesser is highlighted amber and gets a `selectCentralWidgetDeck` over the ten number decks
   (90 s, 1 s if disconnected, `defaultSelect` random): "which number is the code? … ask anyone to explain
   theirs, then click a number". `guess = codes[indexOf(numberDecks, clicked)]`, `correct = guess == code`;
   the picked deck is highlighted magenta.
8. **Code cracked** (`correct`) — humans +2 (`humans` includes a human Guesser), success animation, 8-s card
   "X cracked it! The code was 7 … The Android was Y".
9. **Code missed** — the code deck is highlighted cyan; 8-s card "Wrong! The code was 7 — X guessed 4";
   `createConversationGroup` (everyone, 🤖); **`createCardVote`** actors = targets = all players, 90 s,
   `get_all_votes`, `allowRevoting`, live results — the discussion happens while the vote is open and it closes
   when everyone has voted (or at 90 s); `destroyConversationGroups`. `accused = voteResult[0]` (fallback: a
   random human, so "nobody voted" = escaped), `isCaught = accused ∈ androids`.
10. **Android caught** → humans +1, success card naming the Android(s). **Android escaped** → each Android +2,
    winner animation on the Androids, "Z is human! The Android was Y" (or "Nobody voted!").
11. **Reveal Android** — `showFakeRole` android to everyone, Androids highlighted magenta for 4 s.
12. **Cleanup** (highlights off, THE CODE label + inspectors reset, answer cards → `discard`, `removeWidget`,
    `currentMinScore`) → **End game?** (Emeralds host vote, `checkWinCondition`) → **Reset scores** (`skip: !reset`)
    → **End clip** → **Change players** (both spectator flags, empty).

Scoring per the spec: cracked → humans +2 each, Android 0; missed + caught → humans +1 each; missed + escaped →
each Android +2. Most points wins, ties share.

## Deviations from the brief / spec, and decisions to look at

1. **The Guesser clicks a number card instead of a `createVote` 1–10 target_poll.** The answers had to be on the
   board anyway (spec), so a modal vote on top of it would squish the widget (validator warning; the lessons in
   BUILD_BRIEF say prefer the board) and `feedback_cards_vs_votes` says 10 positions on a spectrum want cards.
   The ten number cards double as the visible scale all round. This is what forces `dist_cards`.
2. **The Android is drawn from all players, the Guesser included** (spec: "the Guesser may also be the Android —
   then they must miss on purpose"). A Guesser-Android gets a distinct briefing ("miss on purpose, then survive
   the vote"); if they still hit the code, humans (= everyone but them) score as usual. At 8+ the second Android
   is drawn independently, so both can be answerers or one can be the Guesser. If you would rather keep the
   Guesser always human, change `androids` to `randomElementsList(answerers, …)` in `gen_turing_test.py`.
3. **Discussion and accusation are one 90-s `createCardVote`** (revoting on, live results) rather than a separate
   90-s timer followed by a majority vote: players argue while the vote is open and it closes when everyone has
   clicked. Plurality wins (`voteResult[0]`); a tie takes the engine's first-listed target. `createConversationGroup`
   is called around it purely because the spec asked — if it changes anyone's audio routing on staging, delete the
   two actions in "Code missed".
4. **Two Androids:** if the accused is *either* Android → humans +1, both Androids 0; otherwise both Androids +2.
5. **"Answers are read out in turn"** — all cards appear on the board at once, labelled with the author, and the
   Guesser's prompt tells them to ask anyone to explain theirs. No per-player read-aloud gate (it would add a
   timed action per answerer to a 3-minute round).
6. **The code is in the `createInput` question** (answerers only, `private: true`) as well as in the private
   briefing, so nobody loses it while typing. **This relies on `private: true` hiding the modal text from the
   Guesser — please confirm on staging** (see assumptions). Fallback if it leaks: drop `($1)`/the code from
   `fmtWriteAnswerQuestion` — the THE CODE label on the board and the briefing still carry it.
7. **Widget grid has fewer decks than cells** (e.g. 13 decks in `[3,5]`) — same as Who Said That's 7-in-8.
8. **AFK handling:** no example → "(said nothing)" card; Guesser silent → random number; nobody votes → the
   Android escapes ("Nobody voted!"); disconnected Guesser gets a 1-s timer.
9. Number cards are `createCard` with `cardImage` in **`beforeLoopActions`** (created once, never moved); the
   validator is happy, but no shipped game creates cards that early — if they do not render, move the ten
   `createCard`s into a `gameLoopIndex == 0` group after "Tutorial".
10. `testData` on the staging setup still carries Lexicon's member/master/insider role settings; the describe
    PATCH replaced name/banner/description/rules/tags/url.
11. `tutorial` is initialised `false` in `beforeLoopActions` before the mixVote overwrites it (harmless; the
    validator's strings/kit checks pass).
12. No memory note written (deliverables are the files above); the parent can fold this in.

## Unverified engine assumptions (no play-test; wave-1's are still unverified too)

- **`createInput private: true` hides the question text from non-actors** (the Guesser) — the code is in it.
- `createCard` with `preset.cardImage = <url>` renders an image card (Frantic passes a captured URL via `cached`).
- `inspectLabel: true` + `setLabelInspectors` shows a deck label to a subset only (Concealment on prod; Party
  Crasher unverified) — THE CODE must be invisible to the Guesser.
- Multi-actor `createCardVote` with `get_all_votes` + `allowRevoting` + `oneClick`: `lastActionResult.voteResult`
  is the top target(s) list; empty when nobody voted.
- Smart-parallel per-player `createNotification` with computed `to`/`header`/`text`/`image` from index-keyed
  dicts built with `setCachedObjectFieldValue` (Party Crasher pattern).
- `showFakeRole` to a subset (android → androids) then to everyone at the reveal, and `showFakeRole human` from
  all to all as the per-round reset (Lexicon prod pattern).
- `randomElementsList(players, 2)` returns two distinct players.
- `getCachedObjectValue(lastActionResult, guesser, defaultValue: cached "numberDecks.0")` for the SCWD result
  (Who Said That shape).
- `createInput.defaultValue` as a cached strings key; `sublist(prompts, 1, promptCount)` pop-by-index.
- `equals(guess, code)` — both are ints from the same literal list; `formatString` prints them as digits.

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format hoisted
  (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours dropped; 5 learner cards
  (banner / human / android / guesser / winner images) + `tutorial:false`. Welcome uses the host `formatString`
  (`fmtTeachMoment`), duration 8.
- Play-again: Emeralds vote with `playAgainTitle` / `playAgainQuestion` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; `playAgain`/`reset` saveValueInCache left literal (parity). Widget removed in
  Cleanup before the vote and re-created each round.
- PostGame: Emeralds winner notification with `fmtWinnerLine` + `winsWord`/`shareWinWord`; `endClip`.
  `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`.
- 59 strings keys, no orphans (`check_turing_test.py`), incl. `bannerImg`/`wallpaperImg`/`humanImg`/`androidImg`/
  `guesserImg`, both vote target lists + options, every notification/input/SCWD/vote copy, the THE CODE label, the
  🤖 indicator and `promptBank`. No strings key is ever written. `visualSettings` = navy `#0F1B2D` / white / cyan
  `#3FE0D0`; zero per-action colours. Teams: humans `#3FE0D0` (roles human + guesser), androids `#E85498`;
  `rolesPreset` 4..10 (guesser 1 / android 1–2 / human rest), `useDefaultRoles`, no locked roles — roles are
  re-assigned every round anyway.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`,
  `setRole human`, score ← `currentMinScore` cached at Cleanup, `showScore`, `changeLayout`);
  `turnPlayerToSpectatorActions` (players/numPlayers, `changeLayout`); flags on the trailing empty "Change players"
  group. Guesser index, Android draw, answer slots and labels are all rebuilt at Round setup, so a roster change
  between rounds needs nothing else; all 10 answer slots and the 10 number decks exist from the start.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), one round card, one private briefing
  each, one result card per outcome, winner. Scores on cameras, the code on the board.
- feedback_animatebox_empty_list → ✓ `humans` ≥ 2 and `androids` ≥ 1 always (minPlayers 4, ≤ 2 Androids).
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards / hands.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A hidden-role teams (cyan humans / magenta androids), not red/blue.
- feedback_game_naming → ✓ rethemed to Turing Test; own prompts (160, reviewed bank), own copy, own art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in "End clip" and postGame.
- feedback_card_game_required_setup → ✓ every widget deck `public:true`, `changeLayout HIGHLIGHT/VERTICAL`, standard-style avatars; no hands → no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate — own navy circuit board instead of wood so the cream cards and cyan/magenta highlights pop.
- feedback_getcardfield_vs_getobjectfield → ✓ neither used on cards; answers come from the `answers` dict, the guess from deck-name → index.
- feedback_cards_vs_votes → ✓ 10-point scale → cards (SCWD); pick-a-player → `createCardVote` so the board stays visible.
- feedback_widget_hide_around_votes → ✓ the only `createVote` (play-again) runs after `removeWidget`; the `createInput` runs before the widget exists each round.
- feedback_select_central_widget_deck_result → ✓ `getCachedObjectValue(lastActionResult, actor, default)`.
- feedback_voteresult_shape → ✓ `voteResult` saved as a list and unwrapped with `selectElement(append(...), 0)`.
- feedback_no_parallel_for_action_loops → N-A no action loops.
- feedback_parallel_block_patterns → ✓ one smart-parallel block (Briefings) reads precomputed dicts and writes nothing; no dependent blocks; no stage-level skip on it.
- feedback_posthandlers_and_duration → ✓ no postHandlers; the single-actor SCWD uses the `allConnectedUsers` ifElse duration.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score (`currentMinScore` cached at Cleanup), role, lists, layout; no cards/one-off deals.
- describe: five keys, "Turing Test Overview", `4-10` both fields, `3 mins/round` = `timePerRound 3`, fixed section names, `icon.png`, no `<b>`, tags from the live set, url `dist_cards` → ✓.
- staging upload → ✓ open API PATCH, round-trip verified byte-for-byte; never touched try.ludio.gg.

## How to play-test it (Ankit)

1. ptr → New call → "Turing Test" → 4+ players (bots fine) → Start. Expect the navy/cyan welcome with the
   human-vs-android banner, then the host's Everybody!/Nobody! tutorial mixVote; run it once and check the 5 cards
   (banner, human, android, guesser, winner images) read well and do not replay in round 2.
2. Round 1: the 7-s card names the Guesser and shows the scale with its 1/10 anchors. Every player then gets ONE
   private briefing: the Guesser's says "You are the Guesser" (or "…and the Android"), the Android's is magenta
   with the code, the humans' cyan with the code. Then the answerers (not the Guesser) get a private 45-s text
   box whose prompt repeats the code — **check from the Guesser's seat that neither the code nor the input
   modal is visible to them.** Leave one player blank: their card must read "(said nothing)".
3. Board: two rows of number cards 1–5 / 6–10 (cyan rail, 10 amber) above the answer cards, each labelled with
   the author's name, dropping in one per second. **Answerers must see "THE CODE" under the right number; the
   Guesser must not.** Hover a card to check it enlarges and the text fits (font 11 %).
4. Guess: the Guesser (amber camera) clicks a number; it turns magenta. Right → success animation on every human
   (including a human Guesser), +2 each, "X cracked it!" naming the Android. Let the timer run out once: a random
   number must be picked and the round continues.
5. Wrong guess: the code's card turns cyan, "Wrong! The code was 7", then everyone gets the camera vote with the
   🤖 indicator; change a vote before it closes, and confirm it closes as soon as the last player clicks. Majority
   on an Android → "Android caught!", humans +1; otherwise "Z is human!", the Android(s) +2 with the winner
   animation. In both cases the Android's role should then show on their camera for ~4 s. With 8+ players check
   two Androids are drawn (round card says "Two of you are Androids").
6. Host "Keep scores" → round 2 must rotate the Guesser, draw a fresh Android and show a different prompt;
   "Reset scores" zeroes; "I'M SO DONE" ends with the winner / share-the-win banner. Between rounds, have a
   spectator join: they arrive as a human on the lowest score and get a briefing + answer slot next round; a
   leaving player shrinks the board.
