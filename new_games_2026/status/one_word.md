# One Word — build status (2026-09-19)

Retheme of Password. 4–12 players in two teams (Red vs Blue), 5 mins/round, tags
`played in teams, word game, icebreaker`. Built from the `enigma` template's 2-team
skeleton with the standard kit (tutorial mixVote from `templates/enigma.json`, play-again
vote from `templates/emeralds.json`), Fishbowl-style giver rotation via `nextPlayer`, and a
host judgement step for near-miss guesses.

## Where it is

| | |
|---|---|
| Staging setup | `ad094f49-31bb-44dd-b50f-491cecf8bff4` on https://ptr.ludio.gg — name now **One Word** (was "One Word (WIP)"), type FULL |
| Deck | **none** — the board is built at runtime from `createCard` text cards (no `createDeck`), so there is no `one_word_cards.json` and nothing under `/api/deck` |
| Game JSON | `game_jsons/one_word.json` — **0 errors / 4 warnings** (template baseline enigma.json: 0 / 13). All 4 warnings are the same deliberate kind, see "Deviations" #1 |
| Describe JSON | `game_jsons/one_word_describe.json` — 0 / 0 (template baseline 0 / 0); url `dist_cards` |
| Generators | `scripts/one_word/gen_one_word_assets.py` (Pillow art + Cloudinary upload, run with `/usr/bin/python3`), `gen_one_word.py` (bank → game JSON), `push_one_word.py` (raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only; snapshots in `scripts/one_word/staging_snapshots/`) |
| Content bank | `new_games_2026/content/one_word.json` — all 450 words loaded (200 easy / 150 medium / 100 hard), grouped by level into `strings.Default.wordBank = {easy:[…], medium:[…], hard:[…]}` |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/one_word/`, all Pillow-generated flat colour, no third-party art, bytes verified live == origin by sha1):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/one_word/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/one_word/wallpaper.jpg
- board (central-widget background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/one_word/board.jpg
- slot (empty clue-slot `emptyImage`) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/one_word/slot.png
- role avatars — `.../one_word/red_avatar.png`, `.../one_word/blue_avatar.png`

## Word draw policy (my call)

Within a game the difficulty **ramps**: words 1–2 are easy, 3–4 medium, 5+ hard
(`tier = min(wordsThisGame // 2, 2)`). A game to 25 is typically 4–7 words, so most games
see all three tiers once. The **Lightning Round draws easy words only** (speed matters).
Each level has its own consumption pool (`pools[level]`, a `createDict` kept separate from
the pristine strings bank) — no repeats within a session until a level runs dry, then it
refills from the bank. Change `LEVELS`/`tier` in `gen_one_word.py` to mix instead.

## What a game does

**Setup (beforeLoopActions)**: wallpaper → init → welcome (host `formatString`) → tutorial
mixVote → **host picks the two first clue-givers** (`createVote target_point`, 2 answers,
fewer allowed; 1 pick is padded with a random player, 0 picks = two random players) → the
two picks are shuffled onto Red and Blue as team heads, everyone else split evenly →
`setRole` red/blue → team lists re-read via `getPlayersFromTeam` → giver pointers parked one
*before* the head with `prevPlayer` so the first `nextPlayer` lands on the host's picks →
highlights (#D83232 / #4EC1D0) + `changeLayout HIGHLIGHT/VERTICAL` → `showRole` →
`showScore` → "Teams are set" notification.

**gameLoop — one iteration = one clue attempt** (flat; the only nested `[]` loop is the
Lightning Round):
1. *Tutorial* (5 learner cards, ends `tutorial:false`) → *Create board* (once): widget
   `[2,6]` = `worth` (value card, yellow) + `clue_1..5` / `score` (Red n - Blue n) + `clue_6..10`,
   each clue slot a public deck with the `slot.png` empty image; a hidden `discard`.
2. *New game* (when `wordsThisGame == 0`): `startClip`, "Game N - first to 25".
3. *New word* (when `needNewWord`): clear last word's clue cards (only the used slots) and
   labels, draw the password from the level pool, value = 10, **both teams' givers advance**
   (`nextPlayer`), guesser = the player after the giver; Red starts odd words, Blue even;
   roles `redGiver/redGuesser/blueGiver/blueGuesser` set + shown; public "Word N - Red goes
   first" card naming all four; **private** "The password is X" to the two givers.
4. *Clue*: `createInput` to the active giver (30 s, 1 s if disconnected; `checkIfSingle`,
   `lowerCase`, `options.restrictedWords:[password]` — the Interference/Just One guardrails —
   `maxCount 24`; the password and its value are in the question). Result lower-cased.
5. *Legality scan* (`repeat` over `max(len(clue), len(password))` characters): illegal if an
   interior space or hyphen, if `substring(clue,i,i+len(pw)) == pw` (clue contains the
   password) or, for clues of 3+ letters, `substring(pw,i,i+len(clue)) == clue` (password
   contains the clue). Pure `substring`/`equals`/`stringLength` — no unverified selectors.
6. *Illegal clue* → 6-s notification, failure sound, **word forfeited**, nobody scores.
7. *Show clue and guess*: `createCard` into `clue_<n>` (team colour, upper-case clue),
   deck label = giver's name, announce-only "Red Anna's clue: WHISKERS", then `createInput`
   to the active guesser (20 s). Match = exact, or trailing-s either way (case-insensitive).
8. *Host judges* — only on a **near miss** (guess shares the password's first 3 letters,
   e.g. "hibernation" for HIBERNATE): widget hidden, host binary vote "Count it! / No", 15 s,
   one click, no vote = No; widget restored.
9. *Hit*: team score += value (`redScore/blueScore` cached; `updateScore` sets every member
   of both teams to their team's number), scoreboard card refreshed, `animateBox winner` on
   the team, success sound, "Bob got it: CAT!" card. *Miss* (wrong guess **or no clue typed**):
   attempt++, value--, active team flips, worth card refreshed, "Not 'kitty' - passes to Blue,
   now worth 9" (or "No clue from Anna"); at value 0 "Nobody got CAT!" and a new word.
10. *Game point* (a word just ended and a team is ≥ target): gong + "Red reaches 27 -
    Lightning Round!" then the **Lightning loop**: giver/guesser = the leading team's current
    pair; each pass draws an easy word, clue input (duration = remaining budget, budget
    re-read with `getRemainingTimer(lastActionId)` inside the input's own svc — Enigma's
    pattern), legality scan, guess input, +2 per hit; loop ends when the 60-s budget is ≤ 2 s
    or 10 words are done. *Lightning result* card + scores synced.
11. *End game?* (`checkWinCondition`): `endClip`, widget hidden, the Emeralds host vote
    (Reset / Keep / I'M SO DONE), widget restored, `winnerName` = red/blue/tie when DONE.
    *Reset scores* zeroes both teams and the target; *Keep scores* raises the target by 25
    ("Playing on to 50!"). *Round end* caches `currentMinScore`; *Change players* carries
    both spectator flags.

**Win**: `winCondition {red, blue, tie}` on `winnerName`; `winnersInfo.userIds` = the winning
team's ids (everyone on a tie). PostGame: Enigma-style team header ("Team Red wins!" /
"Team Blue wins!" / "It's a tie!") with the final score and the banner, then `endClip`.

**Strings**: every player-facing string is in `strings.Default` (80 keys incl.
`bannerImg`/`wallpaperImg`, all vote target lists + options, team names/colours, `levelNames`,
`lightningLevel`, `wordBank`); zero per-action colours; `visualSettings` = indigo `#2B2D42` /
white / yellow `#FFD166`. Validator cross-check: no cached reference without a writer, no
orphan strings key.

**Spectators (roster open)**: `turnSpectatorToPlayerActions` = newPlayer ← `waitingSpectator`,
players/numPlayers, join the **smaller team** (`setRole`), score = that team's current score
(not `currentMinScore` — see Deviations #6), `showScore`, `showRole`, highlights +
`changeLayout`. Both transitions re-read the team lists and **re-park any giver/guesser
pointer whose player has left** onto the team's first member, so `nextPlayer` never gets a
missing id. Transitions only fire at the trailing "Change players" group, i.e. between clue
attempts.

## Deviations from the brief / spec, and things I could not verify without a call

1. **4 validator warnings kept on purpose**: `createInput` fires while the central widget is
   visible (main clue, main guess, lightning clue, lightning guess). Hiding the board around
   every input would remove the clue history from the screen exactly when the giver needs it
   to craft the next clue; Enigma ships this way on prod (its baseline carries 6 of the same
   warning). `HIDE_WIDGET_ON_INPUT = True` in `gen_one_word.py` wraps all four in
   `removeWidget`/`restoreWidget` and gives 0/0 if you prefer.
2. **Host judgement is a binary `createVote`, not `createConfirmation`.** The brief said
   confirmation, but its result shape is undocumented and no shipped game reads one
   (`allowRejection` appears nowhere); Knockout's `binaryAnswerAliases` +
   `isTargetGotMajority(lastActionResult, countItTargets.0)` is proven. Also **gated to near
   misses** (same first 3 letters, guess ≥ 3 letters) rather than every miss — asking the host
   after each of up to ten wrong guesses per word would stall the game. Set `close` to
   `NOT(hit) AND guessLen > 0` in the generator to ask every time.
3. **One designated guesser per team** (the player after the giver in team order), not a
   team-scoped input: a `scope:"team"` input would include the giver, who knows the answer.
   Teammates confer aloud; the opposing team hears it, as on the show.
4. **No clue typed (AFK giver) counts as a miss**, not an illegal clue — the word passes for one
   point less instead of dying.
5. **Legality rule "password contains clue"** is applied only to clues of 3+ letters (so "an"
   inside "banana" is not flagged); "clue contains password" always applies (CATS for CAT is
   illegal, as on the show). Interior spaces/hyphens are illegal; a leading/trailing one is
   ignored in case the frontend does not trim.
6. **Late joiners get their team's score**, not `currentMinScore` — in a team game every
   member's camera must show the team number. `currentMinScore` is still cached at round end
   per the standard checklist, just unused.
7. **Keep scores** after a win raises the target by 25 (the brief does not say what "keep"
   means when someone already reached 25).
8. Team-empty edge: if every player of one team leaves, `nextPlayer` on an empty list is
   uncharted (min 4 players makes this unlikely). A 1-player team makes giver == guesser
   (they type their own answer) rather than crashing.
9. Unverified-in-engine but pattern-backed: `prevPlayer` (in the validator's selector table,
   unused by any shipped game); `substring` with cached/computed start+end (Phantom Ink uses
   it with literals); `setDeckLabels` with `""` labels to blank the slots (may render the
   deck name instead — cosmetic); `createInput` `maxCount`/`lowerCase`/`options.restrictedWords`
   together (Duplicate + Interference use them separately); `getRemainingTimer(lastActionId)`
   after an input that ended by submission rather than timeout (Enigma does the same);
   `createCard` `background` passed via `cached` (payload merge is universal);
   `emptyImage` on a widget deck (Expired uses it).
10. Clue-card text is `fontHeightPercentage 10` on the default 0.625 ratio card; a 13-letter
    clue may need the font dropped to 8 once seen.
11. No memory note written (the deliverables are the files above).
12. **`isAnnounceOnly` audit** (coordinator heads-up: the flag writes a history-panel line only,
    no pop-up). One remains, deliberately: the 1-s "Red Anna's clue: WHISKERS" log line after
    each clue — the clue itself is on the board card everyone sees and inside the guesser's
    input question, so nobody depends on the pop-up. The Lightning Round "Illegal clue -
    skipped" notice **had the flag removed** (now a real 2-s pop-up, costs no lightning time
    since the budget is measured by the inputs' remaining timers). Every other notification
    (word start, private password, hit, miss, illegal clue, lightning start/result, keep,
    winner) is a normal pop-up.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), teams-set, game start (4 s), word start (5 s public + 5 s private to two givers), announce-only clue line, hit/miss cards (the payoff), lightning start/result, keep-scores, winner.
- feedback_animatebox_empty_list → ✓ both `animateBox` calls target a team list that has just scored (non-empty by construction).
- feedback_showscore_usage → ✓ once in beforeLoop; re-called only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate; `winnerName` from the two team totals with an explicit tie.
- feedback_default_team_colors → ✓ Red `#D83232` top, Blue `#4EC1D0` bottom.
- feedback_game_naming → ✓ rethemed to One Word; own copy, own art, own word bank.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the two host votes.
- feedback_startclip_is_for_recording → ✓ `startClip` per game, `endClip` before the play-again vote and in postGame.
- feedback_staging_upload_method → ✓ open API PATCH to ptr, round-trip verified; try.ludio.gg untouched.
- feedback_describe_required_fields → ✓ five keys, "One Word Overview", `4-12` both fields, `5 mins/round` = `timePerRound`.
- feedback_describe_popup_no_bold → ✓ none.
- feedback_card_game_required_setup → ✓ widget decks public, `changeLayout VERTICAL`; no hands so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate — own indigo board instead of wood (no cards are held).
- feedback_getcardfield_vs_getobjectfield → N-A no card fields are read.
- feedback_end_of_round_three_option_vote → ✓ Emeralds vote verbatim (hoisted labels, literals kept in svc).
- feedback_spectator_to_player_checklist → ✓ score, role (smaller team), lists, giver pointers, highlights, layout; no cards to deal.
- feedback_no_parallel_for_action_loops → ✓ the lightning loop is a bare `[]` with `isActionLoop` set in its always-run last group.
- feedback_posthandlers_and_duration → ✓ no postHandlers; single-actor inputs use the `allConnectedUsers` 1-s fallback.
- feedback_widget_hide_around_votes → ✓ removeWidget/restoreWidget around the host judgement vote and the play-again vote.
- feedback_voteresult_shape → ✓ captains read from the full `voteResult` list with explicit `selectElement` unwraps; nothing indexes `lastActionResult.voteResult.0`.
- feedback_parallel_block_patterns / cards_vs_votes → ✓ no parallel blocks; text inputs + a 2-option host vote.

## How to play-test it (Ankit)

1. ptr → New call → "One Word" → 4+ players (bots fine) → Start. Expect the indigo/yellow welcome with the banner, the tutorial mixVote, then the host's "First clue-givers" vote (pick 2; also try picking 1 or 0 — it should pad and still split teams Red top / Blue bottom with the "Teams are set" card naming everyone).
2. Word 1: the board should show "Worth 10", "Red 0 - Blue 0" and ten empty "?" slots; the two givers (role badges "Red Clue-Giver" / "Blue Clue-Giver") get a private "The password is X" card; the Red giver gets the 30-s clue box with the password in it. Type two words or the password itself — the box should refuse; type a clue containing the password (e.g. "cats" for cat) and submit: "Illegal clue!" and a new word.
3. Legal clue: the clue appears in slot 1 in red with the giver's name; the Red guesser gets the 20-s guess box. Guess wrong: "Not 'x' - passes to Blue, now worth 9", the worth card shows 9, and the Blue giver is up with slot 2 in blue. Guess right (also try the plural, e.g. "cats" for CAT): success sound, "Bob got it", every Red camera shows the team score, scoreboard card updates.
4. Near miss: guess something sharing the first three letters of the password (e.g. "hibernation" for HIBERNATE) — the host gets the 15-s "Count it?" vote; "Count it!" scores, "No"/timeout passes the word. A guess that is not close should pass with no host prompt.
5. Reach 25 (or lower `TARGET` in the generator for a quick test): gong + "Lightning Round!", the leading team's giver/guesser get a stream of easy words for 60 s; check the clock keeps counting down across words and each hit adds 2. Then the Reset / Keep / I'M SO DONE vote; "Keep scores" should announce "Playing on to 50!".
6. "I'M SO DONE" ends with "Team Red wins!" (or Blue / tie) and the final score. Mid-game, have a spectator join and a giver leave between attempts: the joiner lands on the smaller team with that team's score and the next word's rotation still names a valid giver and guesser.

## 2026-10-06 — staging (Ankit's play-test fixes), read-back match; prod `172e9f6d` NOT yet updated
- BUILD WITH `LUDIO_NO_SOUND_GAPS=1`: that rebuild of the old generator equals prod raw byte for byte (prod has
  none of the sound-gap filler delays). Local describe was older than prod's - now synced from prod.
- First cluegivers: the host's two picks ARE word 1's givers (redGiver/blueGiver = redFirst/blueFirst +
  `seededGivers`, New word skips the nextPlayer step once). The old prevPlayer pointer trick gave word 1 to others.
- Lightning Round: every password takes the next slot in play order (slot = lIdx); a PASS creates a crossed-out
  card there ("✗ WORD", dark grey #3B3B44, red text) so all ten fill in. Tutorial + rulebook updated.

## 2026-10-06 — ON PRODUCTION `172e9f6d` (Ankit's call), raw + rulebook read back identical
- Clue input: overrideSpellCheck (proper nouns allowed - prod's original setting); guess input: checkIfValid.
  Passed Lightning card reads "❌ WORD". Backup scripts/one_word/prod_backup_20261006_pre_givers_lightning.json.
