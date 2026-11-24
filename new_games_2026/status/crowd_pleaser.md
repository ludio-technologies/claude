# Crowd Pleaser — build status (2026-09-19)

Retheme of Family Feud. 4–12 players in two teams (Red vs Blue), 5 mins/round, tags
`played in teams, trivia, icebreaker`. Built on the One Word generator (its two-team setup,
text inputs, alias match + host judgement vote, standard kit and hoisting), with the board
as face-down text cards on a widget that flip on a hit (Hot Streak's face-down-deck +
`flipOverTopCard` pattern).

## Where it is

| | |
|---|---|
| Staging setup | `86bb0903-13b8-433b-bb1b-7cd830ed6a6d` on https://ptr.ludio.gg — name now **Crowd Pleaser** (was "Crowd Pleaser (WIP)"), type FULL |
| Deck | **none** — the board is built at runtime from `createCard` text cards (no `createDeck`), so there is no `crowd_pleaser_cards.json` and nothing under `/api/deck` |
| Game JSON | `game_jsons/crowd_pleaser.json` — **0 errors / 0 warnings** (template `one_word.json` baseline: 0 / 4). 566 KB |
| Describe JSON | `game_jsons/crowd_pleaser_describe.json` — 0 / 0; url `dist_cards` |
| Generators | `scripts/crowd_pleaser/gen_crowd_pleaser_assets.py` (Pillow art + Cloudinary upload, run with `/usr/bin/python3`), `gen_crowd_pleaser.py` (bank → game JSON), `push_crowd_pleaser.py` (raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only; snapshots in `scripts/crowd_pleaser/staging_snapshots/`) |
| Content bank | `new_games_2026/content/crowd_pleaser.json` — **STARTER BANK WRITTEN BY ME** (the file did not exist when I started): 46 main boards + 16 `fast: true` boards, version 0, flagged in its `notes` for Ankit to review/replace (spec target 120 + 30). The game does not depend on the size |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/crowd_pleaser/`, all Pillow-generated flat colour, no third-party art, bytes verified live == origin by sha1):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/crowd_pleaser/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/crowd_pleaser/wallpaper.jpg
- board (central-widget background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/crowd_pleaser/board.jpg
- back_1 … back_8 (numbered face-down tiles, 960×600 = card ratio 1.6) — `.../crowd_pleaser/back_<n>.png`
- slot_empty (dim tile for ranks the board doesn't use) — `.../crowd_pleaser/slot_empty.png`
- role avatars — `.../crowd_pleaser/red_avatar.png`, `.../crowd_pleaser/blue_avatar.png`

## Bank format (build-time preprocessing)

Each board becomes `{q, n, a[8], c[8], k[8], s[8]}` in `strings.Default.boardBank` /
`fastBank`: question, answer count, texts, panel counts, **alias lists** and 4-letter
**stems**, every list padded to 8 so dotted indexes (`mainAliases.7`) are safe under eager
evaluation. Alias lists = the answer text + the bank's `aliases` + singular/plural variants
(`-s`, `-es`, `-ies`, hyphen/no-hyphen). Draw pools are lists of bank **indexes**
(`mainPool`, `fastPool`), shuffled from `boardIndexes` / `fastIndexes` when dry — no repeats
within a session until the bank runs out; the strings bank is never written.

## What a game does

**Setup (beforeLoopActions)**: wallpaper → init → welcome (host `formatString`) → tutorial
mixVote → **host picks the two first face-off players** (`createVote target_point`, 2
answers, fewer allowed, padded with random players) → they seed Red and Blue, everyone else
split evenly → `setRole` → team lists via `getPlayersFromTeam` → face-off pointers parked one
*before* the picks with `prevPlayer` → highlights (#D83232 / #4EC1D0) + `changeLayout
HIGHLIGHT/VERTICAL` → `showRole` → `showScore` → "Teams are set".

**gameLoop — one iteration = one answer attempt**, driven by a cached `phase` string
(`faceoff / playpass / play / steal / over / idle`):
1. *Tutorial* (5 learner cards, ends `tutorial:false`) → *Create board* (once): widget
   `[3,4]`, ratio `"1.6"`. Row 1 = `question` (cream text card, font 7 %), `bank` (gold,
   the round's running total), `strikes` (`-` / `X` / `X X` / `X X X` in red), `score`
   (Red n - Blue n). Rows 2–3 = `ans_1..ans_8`, public **face-down** decks with a numbered
   `cardback` and the dim `emptyImage` for unused ranks. Off-board: hidden `stage` and
   `discard`.
2. *New game* (`roundInGame == 0`): `startClip`, "Game N - first to 300".
3. *New round*: round++, multiplier = `multipliers[min(round-1, 3)]` = 1/1/2/3, clear the
   previous board's slots (only the ones used), draw a board, **lay it face down**: for each
   answer `createCard` (upper-case text, cream, font 12 %, ratio 1.6) into hidden `stage`,
   then `moveCards qnt:1 facedown:true` into `ans_i`. Question/bank/strikes cards refreshed.
   Both face-off pointers advance (`nextPlayer`), roles `redFace` / `blueFace` shown. "Round N
   - worth xM" card with the question and the two names.
4. *Face-off input*: one `createInput` to **both** face-off players (15 s, `get_all_values`,
   private). Each answer is lower-cased, a leading `the/a/an/my` stripped, then matched
   (`mIdx` = lowest alias-list hit, cascade of 8 `contains`) and near-miss-checked
   (`nIdx` = lowest **unrevealed** answer whose 4-letter stem equals the guess's, guess ≥ 4
   letters, only when there was no auto hit).
5. *Face-off judge Red / Blue* (near miss only): host binary vote "Count it? / No", 15 s.
6. *Face-off resolve*: hits are flipped (`flipOverTopCard` + label "34 points") and banked;
   higher rank wins control; same answer from both → control alternates by round (odd = Red);
   nobody hit → the next two players face off (pointers rotate, roles re-shown), and after
   **3 misses** control goes to the alternating team by default. Result card names both
   answers and their points / "not on the board" / "no answer".
7. *Play or pass*: `createVote target_poll` Play / Pass to the whole controlling team (15 s,
   majority; nobody votes = Play). Playing team's pointer starts at its face-off player.
8. *Answer*: `answerer = nextPlayer(playTeam, playPtr)`, `createInput` 20 s (1 s if
   disconnected). The board state travels in the prompt ("question | On the board so far:
   … | Strikes: n") because the widget is hidden while typing (see Deviations #1).
9. *Host judges* (near miss only) → *Hit* (flip + label + bank, success sound, "Anna: TOWEL
   - 11 points!"; `mainN` answers found = "clears the board", round over) | *Strike*
   (strikes card, failure sound; text distinguishes not-on-board / already showing / no
   answer; 3 strikes → steal).
10. *Steal*: gong + "Blue can steal!" card, then ONE `createInput` (25 s) to the stealing
    team's face-off player (they confer aloud). Near-miss judge, then *Steal resolve*: hit →
    flip + bank goes to the stealers; miss → the playing team keeps it.
11. *Round over*: remaining answers flip (0.6-s delay each, labels set), round points = bank ×
    multiplier added to the winner (`redScore/blueScore`; `updateScore` sets every member of
    both teams), score card refreshed, `animateBox winner`, clap + "Red wins the round: 87 x 2
    = 174!". `gamePoint` = a team ≥ target.
12. *Fast Money* (`gamePoint`): leading team, player = the one after its face-off player,
    gong card; then a `repeat 5` group: draw a fast board, `createInput` 20 s, alias match
    (no host judge here — speed), count added to `fastTotal` (shown on the bank card), 3-s
    result card per question. *Fast Money result*: ≥ 200 → +100 to the team, gong,
    `animateBox`; else "so close".
13. *End game?* (`checkWinCondition`): `endClip`, widget hidden, the Emeralds host vote
    (Reset / Keep / I'M SO DONE), widget restored, `winnerName` = red/blue/tie when DONE.
    *Reset scores* zeroes both teams; *Keep scores* raises the target by 300 ("Playing on to
    600!"); both restart at round 1 (multipliers reset). *Round end* caches
    `currentMinScore`; *Change players* carries both spectator flags.

**Win**: `winCondition {red, blue, tie}` on `winnerName`; `winnersInfo.userIds` = the winning
team's ids (everyone on a tie). PostGame: team header ("Team Red wins!" / "Team Blue wins!" /
"It's a tie!") with the final score and the banner, then `endClip`.

**Strings**: every player-facing string is in `strings.Default` (106 keys incl.
`bannerImg`/`wallpaperImg`, all vote target lists + options — `playPassTargets/Options`,
`countItTargets/Options`, `everybodyNobodyTargets/Options`, `resetScoresKeepScoresTargets` —
team names/colours, `strikeMarks`, `multipliers`, `boardBank`, `fastBank`, index lists); zero
per-action colours; `visualSettings` = navy `#14213D` / white / gold `#FCA311`. Cross-check:
no cached reference without a writer, no orphan strings key, no strings key overwritten.

**Spectators (roster open)**: `turnSpectatorToPlayerActions` = newPlayer ← `waitingSpectator`,
players/numPlayers, join the **smaller team** (`setRole`), score = that team's current score,
`showScore`, `showRole`, highlights + `changeLayout`. Both transitions re-read the team lists,
re-park `redFace` / `blueFace` / `playPtr` onto the team's first member if their player left,
and recompute `playTeamList` / `otherTeamList`. Transitions only fire at the trailing "Change
players" group, i.e. between answer attempts.

## Deviations from the brief / spec, and things I could not verify without a call

1. **Widget hidden around every prompt** (`HIDE_WIDGET_ON_INPUT = True`, 0 warnings, as the
   brief asked). The cost: while a player types, nobody sees the board for up to 20 s. The
   prompt text carries the question, the answers revealed so far and the strike count, and
   the board returns before every flip. `False` in the generator keeps the board visible with
   One Word's 4-warning profile (plus 4 more for the votes) — Ankit's call after seeing it.
2. **Reveal mechanism**: `createCard` face-up into a hidden `stage` deck, then `moveCards
   qnt:1 facedown:true` into the numbered slot; a hit is `flipOverTopCard` on that slot (the
   proven Rat in the Kitchen / Hot Streak path) rather than trusting `createCard` to land
   face-down. Not verified: that a card *created* by `createCard` and moved face-down shows
   the deck's `cardback`, and that `flipOverTopCard` then shows its generated face. If it does
   not, the fallback is a face-up copy moved in on a hit (no flip).
3. **Widget `[3,4]`, not `[2,4]`**: the extra top row holds the question, bank, strikes and
   score cards so the board state is on screen. The question card is a single text card
   (font 7 %, ratio 1.6); whether `createCard` wraps a ~55-character line is unverified — the
   question is also in the round card and every prompt. Bank questions are kept ≤ 62 chars.
4. **Matching is exact-alias, not substring**. The engine has no substring search or
   list-filter selector, so "contains" is approximated by: lower-case, strip a leading
   the/a/an/my, then membership in the answer's alias list (text + bank aliases + plural
   variants). Anything else with the same first four letters as a hidden answer goes to the
   host; the rest is a strike. Two boards had answers sharing a 4-letter stem — renamed
   (`Pricey gym`, `Fix hair`); the bank notes say to avoid it.
5. **Host judgement is a binary `createVote`, not `createConfirmation`** (One Word's reason:
   its result shape is undocumented; `isTargetGotMajority` on `binaryAnswerAliases` is
   proven). It is gated to near misses so the host is not asked after every strike. **The
   host is a player**: the judge question names the hidden answer, so the host learns one
   answer per judgement — inherent to a player-host judge; noted, not solved.
6. **Face-off tie / no-hit rules are mine**: simultaneous typing means no "first buzz", so a
   shared answer gives control to the team whose round it is (odd Red, even Blue); three
   no-hit face-offs give control to that same team by default instead of looping.
7. **Play or pass is a team majority vote** (not one captain); no vote = Play.
8. **Steal answer comes from one player** (the stealing team's face-off player), typed after
   conferring aloud — a team-scoped input would include everyone and has no single result.
9. **Fast Money is one player, five questions, no second player and no host judge**, per the
   brief's "one player" spec; 200+ = +100 team points (the brief said "bonus" without a
   value). Rounds 5+ stay at ×3. Sudden death skipped as instructed.
10. **Keep scores** raises the target by 300 and restarts the round counter (so multipliers
    ramp again).
11. Unverified-in-engine but pattern-backed (same list as One Word plus the board): `prevPlayer`;
    `substring` with computed start/end (article strip; `end: 64` relies on JS clamping);
    `createInput` with **two actors** and `get_all_values` (Who Said That uses all players);
    `getCachedObjectValue` reading fields off a dict pulled from a strings list with
    `selectElement`; `contains` on a dotted list-of-lists ref (`mainAliases.3`);
    `setDeckLabels` with `""` labels; `emptyImage` + `cardback` on the same face-down deck;
    `moveCards` out of a deck whose top card was flipped face-up; `removeWidget` /
    `restoreWidget` while slots hold flipped cards (Hot Streak does the same);
    `createCard ratio: 1.6` + widget `ratio: "1.6"` (Who Said That).
12. Answer-card text is `fontHeightPercentage 12` on a 1.6-ratio card; the bank keeps answer
    text ≤ 16 characters. Drop to 10 if the longest ones clip.
13. `isAnnounceOnly` is not used anywhere — every notification is a real pop-up.
14. No memory note written (the deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), teams-set, game start (5 s), round card (6 s), face-off result, play/pass result, hit/strike cards (the payoff, 4 s), steal prompt + result, round result, Fast Money intro/per-question/result, keep-scores, winner. No notification duplicates something already on screen except the hit card, which carries the points while the board is being restored.
- feedback_animatebox_empty_list → ✓ both `animateBox` calls target a team list (non-empty by construction; the Fast Money one is skipped without the bonus).
- feedback_showscore_usage → ✓ once in beforeLoop; re-called only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate; `winnerName` from the two team totals with an explicit tie.
- feedback_default_team_colors → ✓ Red `#D83232` top, Blue `#4EC1D0` bottom.
- feedback_game_naming → ✓ rethemed to Crowd Pleaser; own copy, own art, own boards ("our panel", not a survey).
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the two host votes.
- feedback_startclip_is_for_recording → ✓ `startClip` per game, `endClip` before the play-again vote and in postGame.
- feedback_staging_upload_method → ✓ open API PATCH to ptr, round-trip verified; try.ludio.gg untouched.
- feedback_describe_required_fields → ✓ five keys, "Crowd Pleaser Overview", `4-12` both fields, `5 mins/round` = `timePerRound`.
- feedback_describe_popup_no_bold → ✓ none.
- feedback_card_game_required_setup → ✓ widget decks public, `changeLayout VERTICAL`; no hands so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate — own navy board instead of wood (no cards are held).
- feedback_getcardfield_vs_getobjectfield → N-A no card fields are read (board data lives in cache, not on the cards).
- feedback_end_of_round_three_option_vote → ✓ Emeralds vote verbatim (hoisted labels, literals kept in svc).
- feedback_spectator_to_player_checklist → ✓ score, role (smaller team), lists, face-off/play pointers, highlights, layout; no cards to deal.
- feedback_no_parallel_for_action_loops → ✓ no nested loops; Fast Money is a `repeat` group.
- feedback_posthandlers_and_duration → ✓ no postHandlers; single-actor inputs use the `allConnectedUsers` 1-s fallback (the two-actor face-off input is a fixed 15 s).
- feedback_widget_hide_around_votes → ✓ removeWidget/restoreWidget around every input, judge vote, play/pass vote and the play-again vote.
- feedback_voteresult_shape → ✓ captains read from the full `voteResult` list with explicit `selectElement` unwraps; inputs read `lastActionResult[<actor>]`; poll votes use `isTargetGotMajority`.
- feedback_parallel_block_patterns / cards_vs_votes → ✓ no parallel blocks; text inputs + 2-option votes.
- feedback_card_sets_format / card_json_required_fields → N-A no cards JSON.

## How to play-test it (Ankit)

1. ptr → New call → "Crowd Pleaser" → 4+ players (bots fine) → Start. Expect the navy/gold welcome with the banner, the tutorial mixVote, then the host's "First face-off" vote (pick 2; also try 1 or 0 — it should pad and still split Red top / Blue bottom with the "Teams are set" card).
2. Round 1: the board should show "Get ready!" → the question card, "0" bank, "-" strikes, "Red 0 - Blue 0", and the answer slots as numbered face-down tiles (unused ranks dim). The two face-off players (badges "Red Face-Off" / "Blue Face-Off") get the 15-s box at the same time; the board hides while they type and comes back for the flips.
3. Face-off: type one answer that is on the board (with "the " in front, and try the plural) and one that is not — the hit should flip its numbered tile with a "34 points" label, the bank card should update, and the result card should name both answers and who takes control. Type nothing on both: "Nobody hit the board - next two up!" and the badges move to the next two players. Type a near miss (same first four letters as a hidden answer, e.g. "sungl" for SUNGLASSES): the host gets the 15-s "Count it?" vote.
4. Play or pass: the controlling team gets the Play/Pass vote; Pass should hand the board to the other team ("Red passes - Blue plays"). Then answers rotate through that team one at a time: a hit flips + banks, a repeat of a showing answer is a strike ("already up there"), no answer is a strike; the strikes card should read X, X X, X X X and the third strike should bring the gong + "Blue can steal!" and one 25-s box for Blue's face-off player. Try both a stealing hit and a miss; the remaining tiles should flip either way and the round card should show bank × multiplier and both scores on every camera.
5. Play to 300 (or lower `TARGET` in the generator for a quick test; round 3 should say "worth x2", round 4 "x3"): gong + "Fast Money!" for the leading team, five 20-s questions to one player with a 3-s result each and the bank card counting up; 200+ should give the bonus card + animation. Then the Reset / Keep / I'M SO DONE vote; "Keep scores" should announce "Playing on to 600!" and the next round should be round 1 again.
6. "I'M SO DONE" ends with "Team Red wins!" (or Blue / tie) and the final score. Mid-game, have a spectator join and a face-off player leave between attempts: the joiner lands on the smaller team with that team's score and the next round still names two valid face-off players.
