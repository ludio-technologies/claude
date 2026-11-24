# Airlock — build status (2026-09-20)

Retheme of Push the Button. 4–10 players, **fixed roster**, ~15 min, tags `social deduction, drawing game,
creativity`. Hidden aliens (1 at 4–6 players, 2 at 7–10; they know each other) sit in a crew that runs a fixed
number of tests; humans and aliens get slightly different prompts, answers go on the board, the crew argues,
and anyone can push the button once to call a unanimous ejection vote.

## Where it is

| | |
|---|---|
| Staging setup | `2056ef0c-c912-4f5e-b1aa-8edf0dcc3d9e` on https://ptr.ludio.gg — name now **Airlock** (was "Airlock (WIP)"), type FULL |
| Deck | **none** — answer cards are `createCard` at runtime (text or captured drawing); no `airlock_cards.json`, nothing on `/api/deck` (verified: no `airlock*` rows) |
| Bundle | `../setups/ludio-v1-engine-setup/dist_cards/app.output.js` (widget + createCard) |
| Game JSON | `game_jsons/airlock.json` — **0 errors / 0 warnings** (templates party_crasher.json / stitch_up.json are also 0/0) |
| Describe JSON | `game_jsons/airlock_describe.json` — 0 / 0 |
| Generators | `scripts/airlock/gen_airlock_images.py` (Pillow art + Cloudinary upload, sha1 read-back), `gen_airlock.py` (bank + kit → game JSON + describe JSON), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET diff; `--verify` for diff only; snapshots in `scripts/airlock/staging_snapshots/`) |
| Content bank | `new_games_2026/content/airlock.json` v1 — all **150** items loaded (60 draw / 60 write / 30 choice), pre-grouped by type into `strings.Default.testBank = {draw: [...], write: [...], choice: [...]}`; the bank is never written (per-game shuffled copies live in `pools`, consumption index in `poolIdx`) |
| Push | PATCH raw 200, PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/airlock/`, Pillow, flat colour, no third-party art; version-less URLs,
bytes sha1-verified against the live URL):
- banner 1080² (airlock door, alien peeking, red button; no text) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/airlock/banner.png
- wallpaper 1600×900 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/airlock/wallpaper.png
- panel_bg 1400×700 (widget background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/airlock/panel_bg.png
- button 600×750 (the PUSH THE BUTTON deck) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/airlock/button.png
- allclear 600×750 (the ALL CLEAR deck) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/airlock/allclear.png
- human 600² / alien 600² (role avatars + notification images) — `.../airlock/human.png`, `.../airlock/alien.png`
- no_answer 600×750 (card for a testee who submitted nothing) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/airlock/no_answer.png

Play: `https://ptr.ludio.gg/?setup=2056ef0c-c912-4f5e-b1aa-8edf0dcc3d9e` (not opened by me — no live test, per brief).

## Decisions the brief asked me to state

- **The ship clock is a FIXED NUMBER OF TESTS, not wall-clock time**: `testsByPlayers` in strings = 5 tests at
  4–6 players, 6 at 7–10 (`gameInitOptions.time: 15`, describe "15 mins"). Every notification and the captain's
  vote say "Test n of N". A wall-clock version would need `getRemainingTimer` bookkeeping across six different
  action types per test (two captain votes, the hack vote, drawing/input/vote, the discussion SCWD, the ejection
  vote) and is not proven anywhere; the test count is deterministic and tunable in place. With ~3 min per test
  a game runs 15–20 min.
- **The per-testee prompt variant is computed from the role inside the test flow**: `Prepare prompts`
  (sequential `repeat numTestees`) writes spaIndex-aligned lists `testeeSingles`, `testPrompts`,
  `testDurations` — variant = `contains(aliens, testee)` XOR `testee == hackTarget` → `item.alien` else
  `item.human`. The smart-parallel `Run the test` block only reads them (feedback_parallel_precompute_pattern)
  and writes exactly one thing per branch: `testResults[spaIndex]` via an inlined `setCachedObjectFieldValue`
  (Frantic's `drawingMap` / Stitch Up's `segKUrls` pattern). The three test actions sit in ONE parallel group
  with per-action `skipCondition` on `testType` (no stage-level skip on a parallel block).
- **Results shown to all**: one card per testee in a widget slot (`[1, 5]` widget: 3 answer slots + ALL CLEAR +
  PUSH THE BUTTON), the slot labelled with the testee's name — a drawing is `createCard.cardImage` = the
  capture URL (Frantic), a written answer / a chosen option is a text card. The crew is told the HUMAN prompt
  (6-s "Results" card, and again in the discussion prompt); the alien prompt is never shown.
- **One-shot hack** (per alien team, per game): a private `createVote` to the living aliens right after the
  testees are picked, options "Hack <name>" per testee + "Hold the hack", 15 s. **It runs every test** — once
  spent only "Hold" is offered — so the timing of the phase never tells the humans whether the hack is gone
  (the original's non-decrementing counter, done differently). A hacked human gets the alien prompt, a hacked
  alien the human prompt; the aliens get a 4-s private confirmation, nobody else is told.
- **The button** is a deck in the widget, live during the discussion `selectCentralWidgetDeck` (actors = the
  captain ∪ living players who still hold their button; decks = ALL CLEAR + BUTTON; 75 s). A button-holder
  clicking BUTTON → press; the captain clicking ALL CLEAR (or the timeout, `defaultSelect`) → discussion over;
  any other click is ignored and the clock resumes with the remaining time (Party Crasher's loop, but as a
  bounded `repeat` of 6 with a per-action skip — the engine doc says inner loops are `repeat`, and no shipped
  game nests `[]` inside `[]`). Six stray clicks in one discussion simply end it.
- **Ejection vote = the brief's single vote**: `createCardVote`, actors = targets = living players, 45 s,
  live results. Unanimous minus the target = every living player EXCEPT the top-voted player voted for them
  (the accused's own vote is irrelevant; a non-voter counts as "no"). Pass → `killPlayers`, `showRole` of the
  ejected to everyone, reveal card; fail → "No consensus". Either way the presser's button is spent.
  (Not the original's presser-picks-then-yes/no two-step: one vote instead of two, board stays visible.)
- **Win conditions**: human ejected → aliens win immediately; last alien ejected → humans win immediately;
  every living button spent with an alien aboard → aliens win; tests exhausted with an alien aboard → aliens
  win. Each member of the winning team +1 (main score = games won, the Hostile Takeover model), roles revealed
  to all, then the Emeralds Reset / Keep / I'M SO DONE host vote — a rematch keeps the roster, re-randomises
  the aliens, revives the ejected (`makeAllPlayersAlive`), restores every button.
- **Captain** rotates through the living players in a per-game shuffled order (`captainOrder ∩ alive`, indexed
  by test number); the captain never takes their own test. Testees: 2 at 4–5 players, 3 at 6–10
  (`testeesByPlayers`), clamped to the living non-captain pool. AFK captain → random test type / random testees;
  disconnected actors get 1-s timers.

## What a test does (the `[]` loop inside one game)

1. **Test setup** — `testNum`, captain, `testPool`, `numTestees`, per-test state reset, captain highlighted
   gold, 4-s "Test n of N — Captain: X" card.
2. **Captain chooses the test** (`target_poll` Draw / Write / Multiple choice, 15 s) → `testType` via
   `testTypeKeys`; the item is `pools[testType][poolIdx[testType] mod len]`, index advanced (wraps if a pool is
   exhausted — 60/60/30 items, so never within one game).
3. **Captain picks the testees** (`target_point`, `answersQuantity = numTestees`, `allowFewerAnswers`, padded
   from a shuffled pool like One Word's captains pick, 25 s) → testees highlighted cyan, 3-s "Testing: A, B, C /
   Room: …" card.
4. **Build hack options** (repeat) + **Alien uplink** (private vote to living aliens, 15 s) → `hackTarget`.
5. **Prepare prompts** (repeat) → **Run the test** (smart parallel: `createDrawing` 45 s portrait, capture,
   private, 6 tools + 10 colours / `createInput` text 40 s / `createVote` over the item's 4 options 25 s).
6. **Build the board** (repeat: card + label per slot) → 6-s "results" card with the human prompt →
   **Discussion start** (`restoreWidget`) → **Discussion** (SCWD, repeat 6 with skip-once-resolved).
7. **Button pressed** (skip unless pressed): button spent, 6-s alarm card, `createCardVote` → **Ejected** /
   **No consensus** → **After the alarm** (`aliveHolders`) → **Out of buttons** (aliens win).
8. **Test cleanup** — slot cards → `discard`, labels cleared, `removeWidget` → **Ship clock** (aliens win when
   `testsDone == totalTests` and the game is not already over) → **Test end** (`isActionLoop = NOT gameOver`).

Widget visibility (the validator walks it in document order and it also matches runtime): created + hidden in
`Setup board`; shown only from `Discussion start` to `Test cleanup`, which covers the SCWD and the
`createCardVote`; every `createVote` / `createInput` (captain, hack, write, choice, play-again) runs while it
is hidden.

## Standard kit / hoisting

- Tutorial: hoisted enigma mixVote (`tutorialTitle`, `everybodyNobodyTargets/Options`, `whoNeedsTutorial`),
  no colour overrides; 5 learner cards + `tutorial:false`. Welcome notification with the host `formatString`,
  duration 8.
- Play-again: Emeralds host vote (`playAgainTitle` / `wouldYouLikeTo` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`), `playAgain`/`reset` svc literals kept (parity); it only appears once a game
  has ended. `End game` carries `checkWinCondition`.
- PostGame: Emeralds winner notification (`winnerHeaderFmt` + `winsWord`/`shareWinWord`) + `endClip`;
  `playersWinCondition.winners = getPlayerNamesByIds(getPlayersWithMaxScore)`, `winnersInfo.userIds =
  getPlayersWithMaxScore`, `showScore` in `beforeLoopActions`.
- 92 strings keys, zero orphans: every notification / vote / SCWD copy, vote targets (+ `testTypeKeys`,
  `roomNames`, `reasonTexts` dicts), `bannerImg`/`wallpaperImg`/`panelBgImg`/`humanImg`/`alienImg`/
  `buttonImg`/`clearImg`, `noAnswerUrl`, the deck labels, the tuning tables `aliensByPlayers` /
  `testeesByPlayers` / `testsByPlayers` / `testSecondsByType`, `drawColors`, and `testBank`.
  `visualSettings` = navy `#0B1026` / off-white `#F0F4FF` / red `#E23636`; zero per-action colours.
- Roles: `human` (default) / `alien` (required), teams `humans` `#4EC1D0` / `aliens` `#6CD660`, `rolesPreset`
  for 4..10 alongside `useDefaultRoles: true` (Party Crasher's shape); `New game` re-assigns with `setRole`
  anyway. Aliens see each other's role badge (`showRole from aliens to aliens`) and a private role card naming
  their partner; humans get a private "You are HUMAN" card (smart parallel, precomputed dicts).
- Roster fixed: no spectator sections, no flags, `allowSpectatorBecomePlayer/allowPlayerBecomeSpectator:
  false`. Layout `HIGHLIGHT / VERTICAL / 45`.

## Deviations / engine assumptions I could not verify without a call

Wave-1 is untested, so the assumptions inherited from the templates are listed again here.

1. **`createInput` / `createVote` / `createDrawing` inside one smart-parallel block, one actor per branch**,
   with `lastActionResult` read per branch (`.url` for the capture; `{testeeId: text}` for the input;
   `.voteResult` for the vote). Stitch Up / Frantic prove `createDrawing` in a parallel branch; `createInput`
   and `createVote` in that position are pattern-backed only. If per-branch `lastActionResult` is not isolated,
   two testees could get each other's answer.
2. **Parallel writes to one dict** (`testResults[spaIndex]` via inlined `setCachedObjectFieldValue`) rely on
   the engine mutating the object in place (Frantic's `drawingMap`, Stitch Up's `segKUrls`). If it copies, a
   branch could clobber another's key → a testee shows NO ANSWER although they submitted.
3. **`createCard.cardImage` = a raw capture URL** (Frantic) and a text `createCard` in a portrait `ratio 0.8`
   slot with `fontHeightPercentage 9` — long written answers may need a smaller font (tweak in `gen_airlock.py`).
4. **The private alien vote** (`private: true`, 15 s, every test): what the humans see during it is unverified
   (probably nothing beyond the wallpaper). If it looks like a dead 15 s, drop `HACK_SECONDS` to 10 or add a
   "systems check…" notification before it.
5. **SCWD semantics** (Party Crasher's open questions): non-actors seeing the prompt / countdown is not set
   (`privatePrompt` absent); the timeout result is assumed to be `{}` or `{id: defaultSelect}` — both resolve
   to "ALL CLEAR by the captain"; `getRemainingTimer("select_central_widget_deck")` per
   `feedback_getremainingtimer_scwd`.
6. **`createCardVote` with all living players as actors AND targets, `get_all_votes`, 45 s**, result read with
   `voteResult` (top target) + `getVotersByAnswer(lastActionResult, top)` — `getVotersByAnswer` on a
   createCardVote result is inferred from createVote (Hostile Takeover). If it returns `[]` for a real vote,
   every ejection fails as "no consensus" — that is the symptom to look for.
7. **`killPlayers` mid-loop keeps the dead player in `players`** (they still get every notification and see the
   board, are excluded from `alive` = captaincy / tests / votes / buttons); **`makeAllPlayersAlive` at the top
   of a rematch** (Hostile Takeover's assumption). Dead players are not muted.
8. **`hideRole from players to players`** at the start of every game (harmless on game 1 when nothing is
   shown) and **`showRole from aliens to aliens`** meaning "aliens see the alien badge on each other" — if
   `showRole` shows the badge to everyone instead, delete that action in `Game start` (the private role card
   already names the partner).
9. **Discussion as `repeat 6` + per-action skip** instead of a nested `[]` loop (no precedent for `[]` in
   `[]`; the engine doc prescribes `repeat` for inner loops). Skipped iterations should be instant; if the
   engine pauses on skipped actions you would see a few seconds of nothing after ALL CLEAR.
10. **Numeric dict keys** (`testResults`, `roleTexts` keyed by index) — Emeralds reads a numeric key, Stitch Up
    writes one; coercion assumed.
11. **The hidden widget + `VERTICAL 45 %` layout** (Hostile Takeover's deviation 3): I do not know how the
    band renders while the widget is removed; lower `LAYOUT_PERCENT` if it looks empty.
12. **`target_point` with `answersQuantity` from cache and `allowFewerAnswers`** — fewer picks are padded from
    a shuffled pool, more cannot happen; `voteResult` is assumed a flat id list (One Word reads it that way).
13. **The alien variant is only hidden by the flow**: results never show which prompt a testee had, and the
    game-over card only names the aliens; the hack target is never revealed. If Ankit wants a post-game
    "who was hacked" reveal it is one extra formatString.
14. **`preferredPlayersQnt: [6, 7, 8]`**, min 4, max 10. At 4 players with 1 alien and 2 testees per test, 5 tests
    = 10 test slots over 3 non-captain players — enough, but the aliens' one hack is proportionally strong.
15. No memory note written (the brief's deliverables are the files above). The pre-created staging copy
    carried "(WIP)" and the template's storefront copy; the describe PATCH replaced name/banner/description/
    rules/tags/url; `testData` untouched.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), one private role card, game-start card, per test: 4-s captain card, 3-s testees card, 6-s results card; alarm/eject/no-consensus/clock cards only when they happen; game-over card; post-game winner.
- feedback_animatebox_empty_list → ✓ the only `animateBox` runs on `winners` = `humans` or `aliens`, never empty.
- feedback_showscore_usage → ✓ once in beforeLoop; no spectator transitions.
- feedback_playable_card_enforcement → N-A no playCards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore` (games won).
- feedback_default_team_colors → N-A hidden-role teams (cyan humans / green aliens), not red/blue.
- feedback_game_naming → ✓ rethemed to Airlock; own prompts, own art, own copy, no Jackbox text.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip in Setup board, endClip in postGame.
- feedback_card_game_required_setup → ✓ every widget deck `public: true`, VERTICAL layout; no hands → no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate: hull-panel `panel_bg` instead of wood (spaceship theme).
- feedback_getcardfield_vs_getobjectfield → ✓ neither used on cards; answers are read from `testResults`, not from card objects.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only, after each game.
- feedback_spectator_to_player_checklist → N-A roster fixed.
- feedback_no_parallel_for_action_loops → ✓ the test loop is a bare `[]` with `isActionLoop` set in "Test end"; the discussion resume is a `repeat`.
- feedback_parallel_block_patterns / feedback_parallel_precompute_pattern → ✓ two smart-parallel blocks (role cards, run the test); per-branch inputs precomputed into index-aligned lists/dicts; the only parallel write is one inlined `setCachedObjectFieldValue` with a distinct key per branch; per-action skips, no stage-level skip.
- feedback_voteresult_shape → ✓ every single-choice read is `selectElement(append(voteResult, fallback), 0)`; the multi-pick is `sublist(concat(picked, pad), 0, n)`.
- feedback_widget_hide_around_votes → ✓ widget hidden for every createVote/createInput; the ejection vote is a createCardVote with the board up.
- feedback_posthandlers_and_duration → ✓ no postHandlers; every single-actor timer is the `allConnectedUsers` ifElse (captain votes, per-testee durations).
- feedback_cards_vs_votes → ✓ 3 test types / 4 options / ≤ 4 hack options are votes; cards only for the answers on the board.
- describe: five keys, "Airlock Overview", `4-10` both fields, `15 mins` = `time 15`, fixed section names, `icon.png`, no `<b>`, 3 canonical tags → ✓.
- staging upload → ✓ open API PATCH, round-trip verified.

## How to play-test it (Ankit)

1. ptr → New call → "Airlock" → 4+ players (bots fine for AFK paths) → Start. Expect the navy/red welcome with the banner, the host's tutorial mixVote, then one private role card each: aliens must see their partner's name (7+ players) and an alien badge on each other; humans see only "You are HUMAN". Then "Game 1: 5 tests before the airlock seals".
2. Test 1: the gold-highlighted captain gets Draw / Write / Multiple choice, then a click-the-players pick of 2 (3 at 6+). Check that everyone sees a 3-s "Testing: A, B" card and that the aliens then get the private "Alien uplink" vote (15 s) while humans see nothing incriminating — and that the window still appears on later tests after the hack is spent (Hold only).
3. Pick **Draw**: each testee gets a private portrait whiteboard with THEIR prompt (an alien should see the alien prompt, e.g. "Draw a fox" vs "Draw a cat"). After submit, the board should show one drawing per testee under their name, and the results card must name the HUMAN prompt. Then try Write (text cards) and Multiple choice (the chosen option as a text card).
4. Discussion: confirm everyone sees the prompt/countdown. As a non-captain click ALL CLEAR → nothing (clock resumes); as the captain click ALL CLEAR → next test. Use the hack on a human in some test and confirm that human received the alien prompt.
5. As a button-holder click PUSH THE BUTTON: everyone gets the alarm card, then a camera vote with the board visible. Have everyone but the accused pick the same player → they are ejected, their role revealed, and: human → "ALIENS WIN" immediately; last alien → "HUMANS WIN"; other alien → "There is still an alien aboard…" and play continues. Have one voter abstain in another test → "No consensus", and the presser's button must be gone (they can no longer click it).
6. Let the tests run out with an alien aboard → "The airlock seals" → aliens win; winning team +1 on the score. Host "Keep scores" → game 2 must revive ejected players, pick new aliens and restore every button; "I'M SO DONE" ends with the winner/share-the-win banner naming the top scorers.
