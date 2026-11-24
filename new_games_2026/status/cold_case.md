# Cold Case — build status (2026-09-20)

Retheme of Deception: Murder in Hong Kong. 5–12 players, **fixed roster**, ~15 mins per case, tags
`social deduction, strategic, role play`. One case per gameLoop iteration: a rotating, open **Coroner** runs it;
every other player is a suspect with 4 **evidence** + 4 **method** text cards face up on the central board; a hidden
**Culprit** (plus an **Accomplice** at 6+ and a **Witness** at 7+) picked one of their own evidence cards and one of
their own method cards as the solution; the Coroner describes the pair through six scene tiles; three 2-minute
discussion rounds with one accusation (badge) per suspect; a tile swap between rounds; the Witness steal at the end.
Built from `game_jsons/turing_test.json` (board of createCard text cards, private per-player briefings via
index-keyed dicts, con-artist reveal), `party_crasher.json` (long discussion as a remaining-time SCWD loop, first-click
interrupt, end vote) and `hostile_takeover.json` (fixed roster, no spectator sections/flags); the multi-actor
first-click SCWD shape is Squarefall's (`get_needed_votes` / `neededVotes: 1`). Standard kit from
`templates/enigma.json` (tutorial mixVote) and `templates/emeralds.json` (play-again vote, postGame winner).

## Where it is

| | |
|---|---|
| Staging setup | `7fc2e53f-5aeb-4925-ab64-f31f55267df8` on https://ptr.ludio.gg — name now **Cold Case** (was "Cold Case (WIP)", a Lexicon-derived copy), type FULL |
| Deck | **none** — every board card is a runtime `createCard` text card built from the strings banks (evidence / method / report picks / suspect names / END ROUND / WITHDRAW). No `cold_case_cards.json`, nothing on `/api/deck` |
| Game JSON | `game_jsons/cold_case.json` — **0 errors / 0 warnings** (templates turing_test 0/0, party_crasher 0/0) |
| Describe JSON | `game_jsons/cold_case_describe.json` — 0 / 0; url **`dist_cards`** (the board is a `GenericCardWidget` of `createCard`s) |
| Generators | `scripts/cold_case/gen_cold_case_assets.py` (Pillow art + Cloudinary, sha1-verified, contact sheet), `gen_cold_case.py` (bank + kit → game JSON), `check_cold_case.py` (orphan strings / literal copy / image aliases / deck + preset invariants), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET → diff; `--verify` for diff only; snapshots in `scripts/cold_case/staging_snapshots/`) |
| Content bank | `new_games_2026/content/cold_case.json` (complete, loaded verbatim): `strings.Default.evidenceBank` (200 strings), `methodBank` (90), `sceneBank` (32 `{title, options[6]}`; reordered at build time so `[0]` = Cause of death, `[1]` = Location — the game slices `sceneBank[0:2]` as the always-dealt tiles and shuffles `[2:]` for the 4 random tiles + swap spares). Banks are never written |
| Push | PATCH raw 200, PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal. Never touched try.ludio.gg |

Assets (Cloudinary `images/zee_games/cold_case/`, Pillow, flat colour, no third-party art; every URL version-less and
sha1-verified against both the versioned and version-less URL; contact sheet checked by eye):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/cold_case/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/cold_case/wallpaper.jpg
- board 1600×900 (widget background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/cold_case/board.jpg
- coroner / culprit / accomplice / witness / detective / badge 600×600 (role avatars + notification images) —
  `.../cold_case/coroner.png`, `culprit.png`, `accomplice.png`, `witness.png`, `detective.png`, `badge.png`

Play: `https://ptr.ludio.gg/?setup=7fc2e53f-5aeb-4925-ab64-f31f55267df8` (not opened by me — no live test, per brief).

## Roles by player count (`rolesPreset` five…twelve; roles re-dealt every case)

| players | Coroner | Culprit | Accomplice | Witness | Detectives |
|---|---|---|---|---|---|
| 5 | 1 | 1 | – | – | 3 |
| 6 | 1 | 1 | 1 | – | 3 |
| 7 | 1 | 1 | 1 | 1 | 3 |
| 8 | 1 | 1 | 1 | 1 | 4 |
| 9 | 1 | 1 | 1 | 1 | 5 |
| 10 | 1 | 1 | 1 | 1 | 6 |
| 11 | 1 | 1 | 1 | 1 | 7 |
| 12 | 1 | 1 | 1 | 1 | 8 |

Coroner = `players[gameLoopIndex % numPlayers]` (rotates each case); Culprit random among suspects; Accomplice
random among the rest at 6+; Witness random among the rest at 7+. Teams: `detectives` (detective, witness, blue),
`culprits` (culprit, accomplice, red), `coroners` (coroner, gold). `showFakeRole`: detective to all, coroner to all,
culprit + accomplice to each other only, witness to self only; `showRole` to everyone at the reveal, `hideRole` at
cleanup. Every suspect holds a badge — the Culprit and Accomplice can bluff-accuse (as in the original), which is why
`accusers` starts as all suspects.

## The board (how the cards are shown — "say which")

**Widget grid, not videobox decks.** `createGenericCardWidget` `[numPlayers, 9]` (rows = suspects + 1), ratio 1.6,
own plum board background, `changeLayout HIGHLIGHT/VERTICAL` with percent 50/55/60/65 by player count:

- **Row 0 = the report row:** `next` (red END ROUND card, label "Coroner", clickable by the Coroner only during a
  round), `t0`…`t5` (pale-gold report cards showing the Coroner's pick, deck label = tile title), `cancel` (grey
  WITHDRAW card, exists only during an accusation; `emptyImage: transparent`), `filler` (transparent).
- **Rows 1…N = one suspect each:** a dark name card (`n<s>`), four cream evidence cards (`e<s>_0..3`), four blue
  method cards (`m<s>_0..3`). 11 × 9 + 9 + discard = **109 `createCustomDeck`s** made once in `beforeLoopActions`
  (all `public: true`, `counter: false`); per case the game slices `allEDecks/allMDecks/allSuspectDecks` to
  `numSuspects × 4/8` and creates the cards in a `repeat numSuspects` group (deck `e<s>_k` ↔ `evidenceDraw[s*4+k]`,
  so a clicked deck name maps straight back to its text and its suspect by index arithmetic).
- Every card has `enlargeOnHover`, `fontHeightPercentage` 15 (13 for names / END ROUND / WITHDRAW). At 10–12
  players the cards are small (12 rows × 9 columns) — hover-to-enlarge is the mitigation; see deviation 7.

Videobox decks were rejected because a videobox deck shows a single stack next to the camera, which cannot display
eight distinct face-up cards, and their `inspectors` are unproven; a widget grid also gives click-to-accuse for free.

## What a case does

1. **Case setup** — roles as above; `evidenceDraw`/`methodDraw` = `sublist(shuffleList(bank), 0, numSuspects*4)`;
   `caseTiles` = 2 fixed + 4 random (`spareTiles` = the rest, `[0]`/`[1]` are the two swap tiles); tile titles and
   options into flat vars `tileTitle0..5` / `tileOpts0..5` and a `tileTitleD` dict; briefing copy precomputed;
   `setRole`/`showFakeRole`; `startClip`; 7-s card "Case N: X is the Coroner … One of you is the Culprit[, one is
   their Accomplice[, and one Witness saw them leave]]".
2. **Briefings** — `repeat numPlayers` builds index-keyed `briefHeaders/Texts/Images`, then one smart-parallel
   private 14-s card each: Coroner (neutral, +1, END ROUND), Culprit ("click ONE of your own evidence + ONE of your own
   method cards … Your Accomplice is X" / "working alone"), Accomplice ("The Culprit is X"), Witness ("You saw X, Y
   leaving — one is the Culprit, the other the Accomplice"), Detective (one badge).
3. **Build board + Deal cards** (widget, 9 cards per suspect row, name cards from `getPlayerNameById`).
4. **The crime** — "Everyone, eyes closed" card (6 s) to all; two **private-prompt SCWDs for the Culprit only**
   (`privatePrompt: true`, decks = their own 4 evidence decks, then their own 4 method decks, 30 s each, random
   `defaultSelect`); `solutionEDeck/MDeck` → texts, `solutionDecks`, `revealText`; an 8-s "The solution" card to
   the Coroner **and the Accomplice**.
5. **Coroner's report** — "The Coroner is examining the body…" (5 s, all); **`removeWidget`**; six private
   `target_poll` votes to the Coroner (targets = that tile's 6 options, question repeats the solution pair, 25 s,
   `oneClick`, fallback random option) → `tilePickD`; `restoreWidget`; `setDeckLabels` t0..t5 = titles; six report
   cards; `createConversationGroup` (everyone, 🔍).
6. **Round r start** (r = 1..3; skipped once `caseOver`) — `roundTimeLeft = 120`, `reportText` rebuilt from the dicts
   ("Cause of death: Poison<br/>Location: Garden…"), 10-s card "Round r of 3 — 2 minutes" with the report and badges
   left.
7. **Discussion loop** `[Discussion r → Accusation r: method → withdrawn → verdict → Discussion r end]`:
   - *Discussion r*: one multi-actor SCWD (`actors = accusers + Coroner`, `decks = evidence decks in play + next`,
     `duration = roundTimeLeft`, `get_needed_votes`/`neededVotes 1`, `defaultSelect next`). After it:
     `remaining = getRemainingTimer("select_central_widget_deck")`, `roundTimeLeft = max(remaining, 3)`,
     `clicker`/`clickedDeck` from the result (fallbacks Coroner / next), `isAccusation = clickedDeck ∈ eDecksInPlay ∧
     clicker ∈ accusers`, `isCoronerEnd = clicker == coroner ∧ clickedDeck == next`, `isTimeUp = remaining < 3`.
     Any other click (a suspect on END ROUND, a badge-less player, the Coroner on a card) just resumes with the
     remaining time — the clock only pauses for a real accusation.
   - *Accusation r: method*: accused = `suspects[eIdx / 4]`, evidence text; a WITHDRAW card is created in `cancel`;
     4-s "X is making an accusation! X points at Y's Umbrella…" to all; SCWD for the accuser only over that
     suspect's 4 method decks + `cancel` (30 s, `defaultSelect cancel`, pulse, reminder); `isWithdrawn`, `isSolved =
     ¬withdrawn ∧ evidence == solutionEDeck ∧ method == solutionMDeck`; WITHDRAW card → discard.
   - *withdrawn*: 4-s "Accusation withdrawn — X keeps their badge".
   - *verdict*: wrong → `accusers −= accuser`, `badgesLeft`, `noBadges` ⇒ `caseOver` + `culpritReason = badges`;
     right → `caseOver`, `detectivesWin`, `solverList`. 8-s card "Case closed! X accused Y: Umbrella + Poison. The
     Coroner nods." (success) or "No. … X's badge is gone. Badges left: N" (failure).
   - *end*: `isActionLoop = ¬(caseOver ∨ isCoronerEnd ∨ isTimeUp)`.
8. **Swap tile after round 1 / 2** (skipped once `caseOver`) — "Round r over, the Coroner is updating the report"
   (5 s); `removeWidget`; vote 1 to the Coroner: which of the four random tiles (titles from `tileTitleD[2..5]`) to
   replace with `spareTiles[r−1]`; vote 2: that new tile's option (solution in the question); `restoreWidget`; old
   report card → discard, new card + `setDeckLabel`, the swapped deck highlighted blue for the next round; 7-s card
   "New tile: Weather — the Coroner replaced Time of day with Weather: Foggy".
9. **Three rounds passed** (skipped if `caseOver`) → `culpritWin`, reason `timeout`.
10. **Witness challenge** (only if `detectivesWin ∧ hasWitness`) — "But there was a witness…" (8 s);
    `createCardVote` for the Culprit at the cameras of `goodTeam` (detectives + witness, 30 s, `get_all_votes`);
    `witnessFound = guess == witness` flips `detectivesWin/culpritWin` (reason `witness`); 7-s result card.
11. **Detectives win** — `goodTeam` +2, `solverList` +1, Coroner +1, success animation, 10-s card "Detectives win —
    X cracked it" + `revealText` (culprit, pair, accomplice, witness). **Culprit wins** — Culprit +3, Accomplice +2
    (skipped at 5 players), Coroner +1, winner animation on `badTeam`, 10-s card headed by reason ("Three rounds
    passed" / "Every badge is spent" / "The Culprit walks free") + `revealText`.
12. **Review case** — `showRole` to all, the two solution decks highlighted gold, Culprit + Accomplice cameras red,
    host SCWD on the solution decks (25 s) to continue. **Cleanup** (conversation group destroyed, highlights and
    roles hidden, report + suspect cards → `discard`, `removeWidget`) → **End game?** (Emeralds host vote,
    `checkWinCondition`) → **Reset scores** (`skip: !reset`) → **End clip**.

Scoring summary: solved → every detective and the witness +2, solver +1 more; culprit walks (timeout / badges /
witness steal) → culprit +3, accomplice +2; Coroner +1 every case regardless. `playersWinCondition` =
`getPlayersWithMaxScore` gated on `playAgain`; `winnersInfo.userIds` the same selector.

## Deviations from the brief / spec, and decisions to look at

1. **Accusation = two board clicks, not three `createVote`s.** The brief said "createVote 'accuse now?' then pick a
   player + one of their Evidence + one Method (three votes)". Clicking an evidence card on the board IS "accuse
   now" and names the player; the second click picks the method from that suspect's four; WITHDRAW (or a timeout)
   cancels with the badge intact. Three modal votes on top of a 12×9 board would have squished it (validator
   warnings) and taken longer; the click flow is the proven SCWD shape (Party Crasher's party clock, Turing Test's
   number rail). If you want a confirmation step, the WITHDRAW card on the method pick already serves as one.
2. **Culprit's pick is a private-prompt SCWD on the board, not `createVote`s.** Same reason: the board must stay
   visible for the Culprit to see their own cards, and a `createVote` there would squish it. `privatePrompt: true`
   (Squarefall) keeps the prompt off other screens; the SCWD result is never displayed. **Please check on staging
   that nothing on other players' screens (a "waiting for X" indicator, pulsing decks) gives the Culprit away
   during those ~30 s** — `pulse` is deliberately NOT set on these two SCWDs. Fallback if it leaks: replace the two
   SCWDs with two `private: true` `target_poll` votes whose targets are the Culprit's card texts, run before
   "Build board" (the briefing would then list their eight cards).
3. **The Coroner's six picks (and the two swap votes) run with the widget HIDDEN** (`removeWidget` → private votes
   → `restoreWidget`) to keep the validator at 0 warnings and the vote UI clean. Cost: the Coroner cannot look at the
   board while choosing. Mitigations: the solution pair is repeated in every vote question, the Coroner has just
   spent ~40 s (case) / 2 min (swap) looking at the board, and the report cards + labels reappear on restore. If
   you would rather the Coroner see the board while voting, delete the `removeWidget`/`restoreWidget` pair in
   "Coroner's report" and the two swap groups (costs 8 validator warnings, all "vote while widget visible").
4. **Everyone waits during the Coroner's picks** (no timer visible; up to 6 × 25 s, usually far less with
   `oneClick`). A 5-s "The Coroner is examining the body…" card announces it. Same for the ~30-s culprit pick
   ("Everyone, eyes closed" — the board is up, so people read it).
5. **Coroner scores +1 per case.** The brief says the Coroner "doesn't win/lose"; the original rulebook has the
   Forensic Scientist win with the Investigators. I gave a flat, side-neutral +1 so a rotating Coroner is not
   permanently a point behind after a one-case night; it never beats a winning side's +2/+3. Set both Coroner
   `updateScore`s to 0 in `gen_cold_case.py` if you want strict neutrality.
6. **Culprit and Accomplice can accuse** (bluff badges, as in the original). A self-accusation is possible (any
   evidence deck is clickable) — it is never correct unless the Culprit accuses themselves with the real pair, which
   is their choice.
7. **Board density at 10–12 players**: 12 rows × 9 columns of text cards. Layout percent scales to 65 % at 11–12
   and every card enlarges on hover; the Coroner's report row and the suspect name cards keep it readable, but the
   evidence/method text will be small at 12. If it is too small, the alternatives are a two-column split (evidence
   grid one round, methods the next — bad for play) or capping at 10 players; a quick lever is `CARD_FONT` (15)
   and `LAYOUT_PERCENTS` in `gen_cold_case.py`.
8. **Discussion is one SCWD per interrupt, not a separate timer** (Party Crasher's pattern). The SCWD prompt shows
   the round number, badges left and the instructions; `privatePrompt` is NOT set so everyone (including badge-less
   players) sees the prompt and countdown. A non-actor cannot click. **Confirm on staging that non-actors see the
   countdown**; if not, the fallback is `actors: players` (the loop already ignores stray clicks).
9. **Round ends** on the timer, on the Coroner clicking END ROUND, on a solve, or when the last badge is spent.
   Between rounds the swap is mandatory (the original lets the Scientist choose; the brief said "swaps one tile").
   Only the four random tiles (`tileTitleD[2..5]`) are offered for replacement — Cause of death and Location are
   fixed, as in the original.
10. **Witness knows both culprits' names but not which is which** — a private text ("You saw X, Y leaving…"), not a
    `showFakeRole` (which would reveal who is who). At 7+ the Accomplice always exists, so the pair is always two
    names. The Witness steal vote is a `createCardVote` for the Culprit at the `goodTeam` cameras (the board stays
    visible); nobody voted → wrong.
11. **AFK / disconnects**: single-actor SCWDs and votes use the `allConnectedUsers` 1-s duration; Culprit timeout →
    random own cards; Coroner timeout → random option; accusation method timeout → withdrawn (badge kept);
    discussion timeout → round over; Witness guess timeout → wrong.
12. `timePerRound: 15` / Describe "15 mins/round" (the brief's "20 min" was the original box time; a case here is
    ~12–15 min: setup ~2, picks ~2, 3 × 2 min discussion, swaps, resolution).
13. `testData` on the staging setup still carries Lexicon's member/master/insider role settings (same as Turing
    Test); the describe PATCH replaced name/banner/description/rules/tags/url.
14. `tutorial` is initialised `false` in `beforeLoopActions` before the mixVote overwrites it (harmless).
15. No memory note written; the parent can fold this file in.

## Unverified engine assumptions (no play-test)

Inherited from the wave 1–3 templates (all still unverified):
- **Turing Test**: `createCard` text cards (`cardText`, `background`, `textColor`, `fontHeightPercentage`) render
  in a `GenericCardWidget` whose `dimensions` is a computed dict lookup; smart-parallel per-player
  `createNotification` with computed `to`/`header`/`text`/`image` from index-keyed dicts built with
  `setCachedObjectFieldValue`; `showFakeRole` to a subset then `showRole` to everyone at the reveal; multi-actor
  `createCardVote` result shape; `getCachedObjectValue(lastActionResult, actor, defaultValue: cached "list.0")` for a
  single-actor SCWD result.
- **Party Crasher**: the SCWD remaining-time loop — `getRemainingTimer("select_central_widget_deck")` is the timer
  id; `duration` from a cached var; `defaultSelect` on timeout yields a recognisable result (`{}` or `{actor:
  next}`); `createConversationGroup`/`destroyConversationGroups` with all players; `emptyImage: "transparent"` on
  empty decks; `setDeckLabel` on a deck that already has a card.
- **Hostile Takeover**: `private: true` single-actor `target_poll` votes show nothing usable to non-actors; the
  payload merge lets `duration` be computed.

New in this build:
- **Multi-actor SCWD with `terminationCondition: get_needed_votes`, `neededVotes: 1`** (Squarefall's "Manipulation
  iteration", prod) ends on the first click and reports `{clicker: deck}`; combined here with `duration` +
  `defaultSelect` for the timeout, which Squarefall does not use.
- **`privatePrompt: true` on a single-actor SCWD hides the prompt from non-actors** (Squarefall sets it) and the
  engine shows no "who is acting" cue to others (assumption 2 above).
- **`target_poll` votes with a cached list of plain strings and no `pollVoteTargetsOptions`** render as plain
  buttons (prod trivia does this with `teams`).
- **`createCustomDeck` with `preset.label: ""` then `setDeckLabels(decks, labels)`** relabels the six report decks
  each case; `setDeckLabel` with a `cached` label on the swap.
- **`changeLayout` with a computed `percent`** (dict lookup by `numPlayers`) in `beforeLoopActions`.
- **109 custom decks + up to 105 text cards per case** — no shipped game has a widget this dense; the `[12, 9]` grid
  is the risk to look at first.
- **`moveCards` with `from` = a cached list of decks** into `discard` (Turing Test's Cleanup does the same).
- **A `[]` action loop whose groups all carry `skipCondition`s except the last** exits on the first pass when
  `caseOver` is already true (rounds 2–3 after an early solve).
- `getPlayerNamesByIds(intersect(goodTeam, voteResult))` → `listToString` for the Witness-guess name (empty string
  when nobody voted).
- `formatString` with five args (`fmtWrongText`); every other format uses ≤ 3.

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format hoisted
  (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours dropped; 6 learner cards
  (banner / culprit / coroner / detective / badge / winner) + `tutorial:false`. Welcome uses the host `formatString`
  (`fmtTeachMoment`), duration 8.
- Play-again: Emeralds vote with `playAgainTitle` / `playAgainQuestion` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; `playAgain`/`reset` saveValueInCache left literal (parity). Widget removed in
  Cleanup before the vote and re-created each case.
- PostGame: Emeralds winner notification with `fmtWinnerLine` + `winsWord`/`shareWinWord`; `endClip`.
  `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`.
- 106 strings keys, no orphans (`check_cold_case.py`), incl. `bannerImg`/`wallpaperImg`/five role image vars/
  `badgeImg`, both vote target lists + options, every notification/vote/SCWD copy, deck labels and card texts
  (`nextLabel`, `nextCardText`, `cancelCardText`), the 🔍 indicator and the three banks. No strings key is ever
  written. `visualSettings` = plum `#2A1A2E` / cream `#F4E9D8` / gold `#C9A227` + `isCardAnimationsOff`; zero
  per-action colours. Roster fixed: `allowSpectatorBecomePlayer/allowPlayerBecomeSpectator: false`, no
  `turn*Actions`, no "Change players" group, no flags (checked by `check_cold_case.py`).

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), one case card, one private briefing each,
  eyes-closed + examining + solution cards (the three "wait" moments), one card per round start / accusation /
  verdict / swap / result, winner. Scores on cameras, the report on the board.
- feedback_animatebox_empty_list → ✓ `goodTeam` ≥ 2 and `badTeam` ≥ 1 always (minPlayers 5).
- feedback_showscore_usage → ✓ once in beforeLoop.
- feedback_playable_card_enforcement → N-A no playCards / hands.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A hidden-role teams (blue detectives / red culprits / gold coroner), not red/blue
  sides.
- feedback_game_naming → ✓ rethemed to Cold Case; own copy, own art, the reviewed content bank.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome and the review
  prompt; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per case, `endClip` in "End clip" and postGame.
- feedback_card_game_required_setup → ✓ every widget deck `public:true`, `changeLayout HIGHLIGHT/VERTICAL`; no hands
  → no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate — own plum board instead of wood so cream/blue/gold cards read.
- feedback_getcardfield_vs_getobjectfield → ✓ neither used on cards; texts come from the draw lists by index,
  tiles via `getObjectField` on bank objects.
- feedback_cards_vs_votes → ✓ 44 evidence positions → board clicks (SCWD); 6-option tile picks → `target_poll`
  votes; pick-a-player (Witness) → `createCardVote` so the board stays visible.
- feedback_widget_hide_around_votes → ✓ every `createVote` runs after `removeWidget` (Coroner picks, swaps,
  play-again); validator 0 warnings.
- feedback_select_central_widget_deck_result → ✓ `getCachedObjectValue(lastActionResult, actor, default)` for
  single-actor SCWDs, `getObjectKeys/Values` + fallback for the multi-actor one.
- feedback_voteresult_shape → ✓ `voteResult` saved as a list and unwrapped with `selectElement(append(...), 0)`.
- feedback_no_parallel_for_action_loops → ✓ the discussion loop is a bare `[]` list with `isActionLoop`.
- feedback_parallel_block_patterns → ✓ one smart-parallel block (Briefings) reads precomputed dicts and writes
  nothing; no dependent blocks; no stage-level skip on it.
- feedback_posthandlers_and_duration → ✓ no postHandlers; single-actor timed actions use the `allConnectedUsers`
  ifElse duration; the multi-actor discussion SCWD's timeout is handled by `defaultSelect`.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → N-A roster fixed (brief).
- describe: five keys, "Cold Case Overview", `5-12` both fields, `15 mins/round` = `timePerRound 15`, fixed section
  names, `icon.png`, no `<b>`, tags from the live set, url `dist_cards` → ✓.
- staging upload → ✓ open API PATCH, round-trip verified byte-for-byte; never touched try.ludio.gg.

## How to play-test it (Ankit)

1. ptr → New call → "Cold Case" → 5+ players (bots fine; 7+ to see the Witness) → Start. Expect the plum/gold
   welcome with the teacup banner, the host's Everybody!/Nobody! tutorial mixVote, and — if you run it — six learner
   cards (banner, culprit, coroner, detective, badge, winner) that do not replay in case 2.
2. Case 1: the 7-s card names the Coroner (player 1 in order) and the roles in play. Each player then gets ONE
   private 14-s briefing: Coroner / Culprit (with the Accomplice's name at 6+) / Accomplice (with the Culprit's
   name) / Witness (two names) / Detective. Then the board: top row END ROUND (red, label "Coroner") + six empty
   report decks; one row per suspect with a dark name card, four cream evidence cards, four blue method cards.
   **Hover a card and check it enlarges and the text fits**; at 10+ players judge whether the grid is readable.
3. "Everyone, eyes closed" → the Culprit (only) gets two prompts on the board: click one of THEIR cream cards, then
   one of THEIR blue cards. **From another seat confirm nothing shows who is choosing.** The Coroner (and
   Accomplice) then get "The solution: X: Umbrella + Poison". The board vanishes for the Coroner's six private
   votes (each names a tile and repeats the pair) and comes back with six pale-gold report cards labelled by tile.
4. Round 1: the 10-s card lists the report and badges left; the SCWD prompt shows the countdown to everyone.
   Have a detective click an evidence card: everyone sees "X is making an accusation", the accuser gets that
   suspect's four blue cards + WITHDRAW (30 s). WITHDRAW → badge kept and the clock resumes where it was. A wrong
   pair → "No." + failure sound, badge gone, badges-left decrements in the next prompt. Let the Coroner click END
   ROUND → "Round 1 over", the board hides, the Coroner picks which random tile to replace and its option, the board
   returns with the new card (blue highlight) and a "New tile" card. Let round 2 time out on its own.
5. In round 3 have someone name the exact pair → "Case closed!" (success sound); at 7+ the Culprit then gets the
   camera vote to name the Witness — try both a right guess (Culprit walks, +3/+2) and a wrong one (Detectives +2,
   solver +1, Coroner +1). In a separate case let three rounds pass, and in another spend every badge: both should
   end with the "Culprit walks" card, the solution decks gold, Culprit/Accomplice cameras red, real roles shown, and
   the host's "click the solution to continue" prompt.
6. Host "Keep scores" → case 2 must rotate the Coroner to player 2, re-deal fresh cards and tiles, and clear the old
   report; "Reset scores" zeroes; "I'M SO DONE" ends with the winner / share-the-win banner. Check the scoreboard
   after each case against the scoring summary above.
