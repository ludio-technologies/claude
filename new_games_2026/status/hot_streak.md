# Hot Streak — build status (2026-09-19)

Retheme of Card Sharks (higher / lower on a row of playing cards, control decided by a 0–100 survey question).
2 players or 2 teams (2–12), 15 min, tags `played in teams, trivia, push your luck`. Skeleton: standard kit
from `templates/enigma.json` (tutorial mixVote, Red/Blue split, highlights + vertical layout, spectator
transitions) and `templates/emeralds.json` (play-again vote, postGame winner); the face-down-row-in-a-widget
mechanics follow the shipped Rat in the Kitchen pattern (facedown custom decks + `flipOverTopCard`) rather than
Rainbow Blackjack's hand/pile mirror, which this game does not need.

## Where it is

| | |
|---|---|
| Staging setup | `27b25234-4101-4389-b0fc-df77532bf6ee` on https://ptr.ludio.gg — name now **Hot Streak** (was "Hot Streak (WIP)"), banner/description/rules/tags/url replaced; raw + describe PATCH 200, re-GET byte-equal to local |
| Deck | **none created** — reuses the existing staging deck `classic_cards` (`623eca55-0894-42f7-85f2-376aa1ac3244`), set `without_jokers` (52 cards, `weight` 2..14, ace = 14), imported twice via `createDeck` as `red_draw` / `blue_draw`. Nothing to PATCH/POST. |
| Game JSON | `game_jsons/hot_streak.json` — **0 errors / 0 warnings** (template baseline `templates/rainbow_blackjack.json`: 0 / 4) |
| Describe | `game_jsons/hot_streak_describe.json` — 0 / 0 (template describe baseline 0 / 1); url `dist_cards` |
| Cards JSON | not needed (shared deck); the validator's createDeck-vs-sibling check is documented as skipped for shared decks like `classic_cards` |
| Generators | `scripts/hot_streak/gen_hot_streak_assets.py` (Pillow art + Cloudinary upload, sha-verified), `gen_hot_streak.py` (bank + kit → game JSON), `push_staging.py` (deck presence check → raw PATCH → describe PATCH → re-GET diff; `--dry`, `--verify`; snapshots in `scripts/hot_streak/staging_snapshots/`) |
| Content | `new_games_2026/content/hot_streak.json` — 150 questions, all integer answers 0–100, no dupes, all loaded into `strings.Default.questionBank` |

Assets (Cloudinary `images/zee_games/hot_streak/`, all version-less URLs verified byte-equal to the versioned upload):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/hot_streak/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/hot_streak/wallpaper.jpg
- widget background (felt) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/hot_streak/table.jpg
- cardbacks 484×680 (same 0.71 ratio as the classic card faces) — `.../hot_streak/cardback_red.png`, `.../hot_streak/cardback_blue.png`
- vote icons (black-path SVGs) — `.../hot_streak/arrow_up.svg`, `.../hot_streak/arrow_down.svg`, `.../hot_streak/freeze.svg`
- the 52 card faces are the deck's own `images/standard_cards/<suit>_<rank>.png` (242×340), registered as image aliases named by card name so a vote can show the current card via `cached image: curName`.

## What was built

**Teams and board.** Random Red/Blue split in `beforeLoopActions` (Enigma; Blue takes the odd player), roles
`redPlayer` / `bluePlayer`, highlights `#D83232` / `#4EC1D0`, `changeLayout HIGHLIGHT VERTICAL` Red top / Blue
bottom. Central widget `[2, rowLen]`: row 0 = `red_0..red_6`, row 1 = `blue_0..blue_6` — one `createCustomDeck`
per slot (`facedown`, `public`, team cardback, slot 0 labelled Red / Blue). Off-board: `red_draw` / `blue_draw`
(the imported deck) and `red_used` / `blue_used`. Widget is re-created at every game start with the row length of
that game (`slotDecksByLen[rowLen]`), so game 3 shows 2×5.

**Game (one gameLoop iteration = one game of the match).**
1. *Game reset / Recall slots / Shuffle / Deal rows / Show board*: every slot and the used pile go back to the
   draw pile, shuffle, `moveCards` 1 card face-down into each slot, widget, `startClip`, "Game N of 3" banner
   (row length, match tally, who answers first), `flipOverTopCard` on both base cards.
2. *The game loop* (`[]` nested loop, one iteration per card call):
   - **Control question** (only when `needQuestion`): teams alternate as the "asked" team. `removeWidget` →
     4-s "Sudden death!" card when it is the game's last question → `createInput type:number scope:team`
     (30 s, `defaultValue -1`, actors = `[askedTeam]`) → `createVote` Higher/Lower to the other team (20 s,
     `oneClick`, majority; skipped when no number was typed) → resolve: caller right → caller controls; caller
     wrong or **exact** guess → asked team controls; **no number typed** → caller controls. Success/failure
     sounds to each side, 6-s reveal card ("The answer is 62 — Team Red said 37, Team Blue called HIGHER —
     correct! Team Blue takes control."), `restoreWidget`.
   - **Call setup**: reads `baseIdx[ctrl]` / `posIdx[ctrl]`, the current card (weight/label/name from the slot
     deck), `canFreeze = pos > base AND NOT suddenDeath`, targets Higher/Lower(/Freeze), and the AFK fallback
     `autoCall` (Freeze when allowed, else Higher if weight ≤ 8, else Lower).
   - **Call vote**: `removeWidget` → `createVote` to the controlling team (card image in the vote, 20 s,
     `oneClick`, `showResultInRealTime`, majority; ties broken at random; nobody voted → `autoCall`) →
     `restoreWidget`.
   - **Freeze**: `baseIdx[ctrl] = pos`, `needQuestion = true`, 4-s card. The other team does not play.
   - **Flip**: `flipOverTopCard` on the next slot (1.5-s delay), read its weight; tie = miss.
   - **Correct call**: `posIdx[ctrl]++`, success sound; reaching the last slot sets `gameWon = ctrl`.
   - **Wrong call**: failure sound + 5-s card showing the offending card ("Team Red called Higher. Same rank
     counts as a miss." / "...The run is swept away and the other team takes a turn."), `posIdx[ctrl] = base`.
   - **Refill draw pile** (only if the draw pile holds fewer cards than the re-deal needs): used → draw, shuffle.
   - **Re-deal the run** (`repeat` over `nextPos − base` slots): each revealed slot after the base, including the
     card that missed, is moved to `<team>_used` and a fresh card is moved in **face-down** from `<team>_draw`.
     This is the "re-cover the run" implementation: **re-dealing the segment** (new cards, as in the show), not
     flipping the same cards back.
   - **Advance**: sudden-death miss → `gameWon = other team`; a first-turn miss → control switches to the other
     team (3-s "Team Blue takes a turn" card), a second-turn miss → `needQuestion`; `isActionLoop = (gameWon == "")`.
3. *Game over*: winning team +1 (`updateScore`, also mirrored in cached `redScore` / `blueScore`), clap +
   `animateBox`, 6-s card ("Team Blue clears the row!" or "Team Red wins game 2!" with the match tally),
   `endClip`, `gameNo++`.
4. *Match over* (first to 2 games): 6-s card, match counters reset → *End game?* (Emeralds host vote with
   `removeWidget`/`restoreWidget`, only after a match) → `winnerName` = red / blue / tie from the cumulative
   scores when the host picks DONE → *Reset scores* (`skipCondition: !reset`, zeroes player scores and the team
   counters) → *End round* (`checkWinCondition`) → *Change players* (both spectator flags, empty).

**Standard kit / hoisting**: Enigma mixVote with title / targets / options / question format hoisted
(`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours dropped; 6 learner
cards + `tutorial:false`. Emeralds play-again vote hoisted (`playAgainTitle`, `playAgainQuestion`,
`resetScoresKeepScoresTargets`, `keepScoresResetScoresOptions`; `playAgain`/`reset` svc left literal).
`winCondition` = `{"Team Red", "Team Blue", "Both teams"}` on cached `winnerName`; postGame = Emeralds
notification with `fmtWinnerLine` + `winsWord`/`shareWinWord`, keyed off `winner == bothTeamsKey` (every
player on the winning team shares the max score, so the Emeralds "count == 1" test would misreport a team win)
+ `endClip`; `winnersInfo.userIds = getPlayersWithMaxScore` (player scores mirror team scores, so this is the
winning team, or everyone on a tie); `showScore` in `beforeLoopActions`. 71 strings keys incl. `bannerImg`,
`wallpaperImg`, `tableImg`, every vote target list + options, post-game copy, `teamNames`, `questionBank`;
`visualSettings` = `#1B1B2F` / white / `#FF6B35`, zero per-action colours. Roster open:
`turnSpectatorToPlayerActions` (newPlayer, alreadySeated guard, smaller team, `setRole`, live team lists =
`getPlayersFromTeam ∩ allPlayers`, score = that team's cumulative score, `showScore`, highlights, layout);
`turnPlayerToSpectatorActions` (lists, highlights, layout); flags on the trailing empty group.

## Deviations from the brief / rules choices

1. **Questions per game are 4 / 4 / 3** (the show's 4-4-3 cap) rather than a flat 4 — game 3 has a 5-card row and
   3 questions is plenty. `MAX_QUESTIONS` in `gen_hot_streak.py` is a one-line change. The last question of each
   game is sudden death: no Freeze, any miss hands the game to the other team; the sudden-death winner may not
   pass (the brief says "no freeze", nothing about pass).
2. **No base-card swap** after winning a question (show rule). Not in the brief; skipped to keep the loop simple.
3. **A miss lets the opponent play, a freeze does not** (show rule; the brief only says "control passes"). After
   the opponent's turn (or a freeze) a new question is asked; the opponent's own miss on that turn also ends the
   question. Questions alternate which team types the number.
4. **Exact guess** on the control question = the asked team takes control (the caller cannot be right).
   **No number typed** in 30 s = the caller team takes control without a vote.
5. **AFK / nobody votes**: Higher-or-lower on the question → random; card call → Freeze when allowed, else the
   statistically better call (weight ≤ 8 → Higher). If nobody on the acting team is connected the timer is 1 s.
6. **Scores** = games won, cumulative across matches ("Keep scores"); the match structure only decides when the
   play-again vote appears. The host cannot end the game between games of a match.
7. **Teams are random**, not host-picked (Enigma template). With 2 players it is 1 v 1; every team decision is
   still a (one-person) team vote / team input.
8. Widget `ratio "0.71"` matches the 242×340 card faces; `enlargeOnHover` deliberately OFF on the slot decks so a
   hover cannot show a face-down card's face.

## Engine assumptions I could not verify without a call

- **Facedown deck + `flipOverTopCard` + re-fill**: slots are created once with `facedown: true`; cards moved in
  show face-down, `flipOverTopCard` reveals one, and a later `moveCards` (with `facedown: true`) into the same
  slot shows face-down again. This is exactly Rat in the Kitchen's per-round flow (prod), so it should hold — but
  it is the load-bearing assumption. If a re-dealt card arrives face-up, the fallback is to recreate the slot
  decks per game.
- **`createInput scope:team` result shape**: read as `lastActionResult[<teamId>]` (`getCachedObjectValue` with
  default −1). Interference reads team inputs via `getObjectValues(lastActionResult)`, Jackpot Genius via a WAW
  widget; the by-team-id key is per the Actions doc. Whether the value arrives as a number or a string is
  unverified (Ballpark's open question) — `greaterThan`/`minValue` coerce in JS.
- **`createVote` `image` from a cached alias** (the current card): `image` is a documented createVote field and
  cached aliases resolve for notifications; the combination is unproven.
- **`createGenericCardWidget` called again each game** with new `dimensions`/`decks` (Rat does this every round
  without `removeWidget` first).
- **`moveCards` with a `cached` `from` deck name** and no `qnt` (moves the slot's single card) — standard, but
  the skip guards on empty decks assume `getDeckCards` on an empty custom deck returns `[]`, not an error.
- **`repeat.qnt` as a computed `maxValue`** selector; `randomNumber` with only `max`.
- If a whole team leaves mid-match (2-player game, one drops), the next team input/vote has no actors — not
  handled (the timer falls to 1 s and the fallbacks fire, but the empty team can never win a question).
- Spectators receive all notifications, including the reveal cards — fine here, nothing is secret.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), one game-start card, the answer reveal, freeze / miss / hand-over cards (each is the payoff of a decision; correct calls are sound + flip only), game / match result, winner.
- feedback_animatebox_empty_list → ✓ both `animateBox` calls are on `winPlayers` and skip when empty.
- feedback_showscore_usage → ✓ once in `beforeLoopActions`, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no `playCards`.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate → `winnerName` from cumulative scores; tie handled.
- feedback_default_team_colors → ✓ `#D83232` / `#4EC1D0`, Red top / Blue bottom.
- feedback_game_naming → ✓ rethemed "Hot Streak", own copy and art, own question bank.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per game, `endClip` at game over and postGame.
- feedback_staging_upload_method → ✓ open API PATCH, round-trip verified.
- feedback_describe_required_fields / no_bold → ✓ five keys, "Hot Streak Overview", `2-12` both fields, "15 mins" = `time`, fixed section names, `icon.png`, no `<b>`.
- feedback_card_game_required_setup → ✓ widget decks public, `changeLayout VERTICAL`, standard avatar; no hands, so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate: own felt `table.jpg` instead of the wood texture.
- feedback_getcardfield_vs_getobjectfield → ✓ only `getObjectField` on `getDeckCards(...)` objects.
- feedback_card_json_required_fields / card_sets_format → N-A shared deck, no cards JSON.
- feedback_end_of_round_three_option_vote → ✓ Emeralds verbatim (hoisted labels), host-only, after each match.
- feedback_spectator_to_player_checklist → ✓ role (smaller team), team lists, score, `showScore`, highlights, layout; no hands or one-off cards.
- feedback_no_parallel_for_action_loops → ✓ one bare `[]` loop with `isActionLoop` set in its last group.
- feedback_posthandlers_and_duration → ✓ no postHandlers; every timed team action has an `allConnectedUsers`-based duration.
- feedback_widget_hide_around_votes → ✓ `removeWidget`/`restoreWidget` around every `createInput`/`createVote`.
- feedback_voteresult_shape → ✓ `voteResult` read as a list, unwrapped with `selectElement(append(..., fallback), index)`.
- feedback_parallel_block_patterns / cards_vs_votes → ✓ no parallel blocks; 2–3 option votes are the right widget.

## How to play-test it (Ankit)

1. ptr → New call → "Hot Streak" → 2 players (bots fine) → Start. Expect the dark/orange welcome with the banner, the tutorial mixVote, then Red on top / Blue at the bottom and a felt board with two rows of 7 face-down cards whose first cards flip face-up after the "Game 1 of 3" card.
2. Question 1: Red gets the number box (30 s); type e.g. 40. Blue then gets a Higher/Lower vote showing "Team Red says 40". The reveal must state the real answer and who takes control; the board must come back.
3. Call a card as the controlling team: the vote shows the current card's face, Freeze is absent on the first call and present after one correct call; the next slot flips 1.5 s after the vote closes.
4. Make a wrong call after 2 correct ones: the miss card should show the offending card, then those three slots (base+1..miss) must come back face-down and the other team should get a "takes a turn" card and a vote on THEIR row; a second miss should trigger a new question.
5. Freeze: the turn should end with no opponent turn and a new question; on the 4th question the "Sudden death!" card should appear, Freeze must be missing, and a miss should end the game for the other team; clearing a row should also end the game with the +1 landing on every camera of the winning team.
6. Win 2 games: the match card, then Reset / Keep / I'M SO DONE; game 3 (if reached) must show 2×5 slots; DONE ends with "Team X wins!" (or "Both teams share the win!"). Have a spectator join between games and confirm they land on the smaller team with that team's score.
