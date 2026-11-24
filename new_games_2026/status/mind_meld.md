# Mind Meld — build status (2026-09-19)

Retheme of Sync. 4–12 players in two teams (Red vs Blue), 5 mins/round, tags
`played in teams, word game, filler`. Built on the One Word skeleton (wave 1, untested):
the same 2-team setup, host-picks-the-two-captains vote, clue-history text cards on a
`[2,6]` board, substring/stringLength clue scans, fuzzy guess matching with a host
"Count it?" on near misses, standard kit (tutorial mixVote from `templates/enigma.json`,
play-again vote from `templates/emeralds.json`), hoisted strings, `visualSettings` palette.

## Where it is

| | |
|---|---|
| Staging setup | `e51cbea6-e456-4312-9e59-1148702588c5` on https://ptr.ludio.gg — name now **Mind Meld** (was "Mind Meld (WIP)"), type FULL |
| Deck | **none** — the board is built at runtime from `createCard` text cards (no `createDeck`), so there is no `mind_meld_cards.json` and nothing under `/api/deck` |
| Game JSON | `game_jsons/mind_meld.json` — **0 errors / 3 warnings** (template baseline one_word.json: 0 / 4). All 3 are the same deliberate kind, see "Deviations" #1; `HIDE_WIDGET_ON_INPUT = True` in the generator gives 0 / 0 (checked) |
| Describe JSON | `game_jsons/mind_meld_describe.json` — 0 / 0; url `dist_cards` |
| Generators | `scripts/mind_meld/gen_mind_meld_assets.py` (Pillow art + Cloudinary upload, run with `/usr/bin/python3`), `gen_mind_meld.py` (bank → game JSON), `push_mind_meld.py` (raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only; snapshots in `scripts/mind_meld/staging_snapshots/`) |
| Content bank | `new_games_2026/content/one_word.json` (shared with One Word) — all 450 words loaded **flat** (levels mixed, as the spec asks) into `strings.Default.wordBank`; drawn without repeats from a consumption `pool` that refills from the bank when dry |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal (twice — the second push added per-clue token-card refreshes) |

Assets (Cloudinary `images/zee_games/mind_meld/`, all Pillow-generated flat colour, no third-party art, bytes verified live == origin by sha1):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/mind_meld/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/mind_meld/wallpaper.jpg
- board (central-widget background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/mind_meld/board.jpg
- slot (empty clue-slot `emptyImage`) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/mind_meld/slot.png
- role avatars — `.../mind_meld/red_avatar.png`, `.../mind_meld/blue_avatar.png`

Palette: violet `#2D1B4E` / white / mint `#7FE3C2` in `visualSettings`; Super Meld cards and the
word card are gold `#F4D35E`; team colours Red `#D83232` / Blue `#4EC1D0`.

## The token economy, and how few modals it takes

Per team: `redOnes`/`redTwos` (6 / 4, shared pool) and `redMelds` — a **list of player ids, one
entry per Meld token** (every player one; the smaller team's random member gets a second entry,
Sync's extra-token rule). Spending a Meld = `removeElement(list, indexOf(list, player))`, so
duplicates work. A team "can play" while `ones + twos + len(melds) > 0` and it has ≥ 2 members.

**One `createVote` per clue — "Who clues?"** (`target_poll`, `get_needed_votes`, `neededVotes 1`,
first click wins, 30 s, private, widget hidden around it):
- actors = the active team minus the guesser minus **the player who gave the last clue**
  (the no-back-to-back rule is enforced by the actor list; a 2-player team lets the same
  player go again, Sync's exception) — plus the **guesser** from the second clue on;
- targets are computed from what the team can afford: `1-word clue` (pool has a 1),
  `2-word clue` (a 2), `Meld: 1 word` (an eligible player holds a Meld), `SUPER MELD` (a Meld
  and no clue yet), `Guess now` (from the second clue on). `pollVoteTargetsOptions` holds all
  five with icons (one/two/heart/fire/hand);
- the voter is read back with `getVotersByAnswer(lastActionResult, choice)`; **any click by the
  guesser means "guess now"** and never spends anything; a Meld click by someone whose Meld is
  gone falls back to a pool 1 (else a 2, else guess); a timeout with no clue yet **burns a
  token** (1 → 2 → Meld) and the guesser guesses blind — without this an AFK team could stall
  the game forever, since the game only ends when tokens are gone;
- the question carries the pool counts, the Meld holders and the clues so far, so the board
  can be hidden during the vote.

Then the chosen player types the clue (`createInput`, 30 s, `checkIfSingle` computed from the
limit, `restrictedWords: [word]`); a `repeat` over the clue's characters counts words (space or
hyphen separated), records the first/last separator and checks "clue contains the word"; a
second `repeat` over the word's characters checks whether the word contains the clue's first or
last word (3+ letters). Too many words or any overlap = illegal clue → word forfeited, token
gone, no steal (Sync: "forfeit that word and any used tokens"). A legal clue lands as a text
card in the next slot (team colour; gold for a Super Meld) labelled "Anna - 2" / "Bob - SUPER
MELD"; a Super Meld, the tiebreak clue or the 8th clue forces the guess.

Guess: one `createInput` to the guesser (20 s). Match = exact or trailing-s either way;
near miss (same first 3 letters) → host binary vote "Count it! / No". Hit = 1 point (2 for a
Super Meld). Miss → **one steal vote** to the whole other team (`get_all_votes`, 20 s, majority):
`Steal with a 1 / 2 / Meld` (each only if they have one) or `Let it go`; the Meld comes off a
player who voted for it if they hold one, else any holder. Then **their on-deck guesser**
(the player `nextPlayer` would name for that team, pointer not advanced) types one guess, same
fuzzy match + host judge; a steal hit is 1 point.

Turns alternate; a team out of tokens is skipped ("Red is out of tokens - Blue keeps playing").
Both out → most points wins → Emeralds host vote (Reset / Keep / I'M SO DONE). **Tie →
tiebreaker**: each team gets one word with a single one-word clue (the vote offers only "Give
the clue"), no tokens, no steal; a hit is +1; after each pair the scores are compared and the
game ends as soon as they differ. Keep scores = tokens refilled, points carried over.

## What a game does

**Setup (beforeLoopActions)**: wallpaper → init → welcome (host `formatString`) → tutorial
mixVote → host picks the two first **guessers** (`target_point`, 2 answers, fewer allowed,
padded with random players) → they lead Red / Blue, everyone else split evenly → `setRole` →
team lists via `getPlayersFromTeam` → guesser pointers parked one *before* the picks with
`prevPlayer` → highlights + `changeLayout HIGHLIGHT/VERTICAL` → `showRole` → `showScore` →
"Teams are set" card (names + token counts).

**gameLoop — one iteration = one word**:
1. *Tutorial* (5 learner cards, ends `tutorial:false`) → *Create board* (once): `[2,6]` widget =
   `red_tokens` + `clue_1..4` + `score` / `blue_tokens` + `clue_5..8` + `word`; hidden `discard`.
2. *New game* (when `needNewGame`): tokens refilled, token cards, `startClip`, "Game N - tokens refilled!".
3. *New word*: pick the team (turn order, skipping a team that can't play; strict alternation in
   the tiebreak), rotate that team's guesser, `activeCluers` = team minus guesser, on-deck steal
   guesser of the other team, draw the word, clear used slots + labels, word card, roles
   (`redPlayer`/`bluePlayer` + `redGuesser`/`blueGuesser` for the active guesser), public "Word N -
   Red guesses" card, **private "The word is X" to the active cluers**.
4. *Clue loop* `[]`: Who clues? → Clue → Clue scan (`repeat` clueLen) → Clue words → Word scan
   (`repeat` pwLen) → Clue verdict → Illegal clue | No clue | Show clue → loop control (token
   cards refreshed; loop while the word is live and nobody forced the guess).
5. *Guess* → *Host judges* (near miss) → *Steal?* → *Steal guess* → *Host judges steal* →
   *Word result* (scores, `updateScore` on both teams, `animateBox winner` on the scorers,
   success/failure sound, "Anna got it: CACTUS!" / "Blue steal it" / "Nobody got CACTUS").
6. *Refresh board* → *Game state* (one team just out / both out → game over or tiebreak /
   still tied) → *End game?* (`endClip`, widget hidden, Emeralds vote, `winnerName`) → *Reset
   scores* | *Keep scores* → *Round end* (`currentMinScore`) → *Change players* (both flags).

**Win**: `winCondition {red, blue, tie}` on `winnerName`; `winnersInfo.userIds` = the winning
team (everyone on a tie). PostGame: "Team Red wins!" / "Team Blue wins!" / "It's a tie!" with the
final score and the banner, then `endClip`.

**Strings**: 101 keys in `strings.Default` (all copy, both vote target lists + options incl. the
tiebreak `tbTargets`, `tokenNames`, `bannerImg`/`wallpaperImg`, team names/colours, `wordBank`);
zero per-action colours. Cross-check: no cached reference without a writer, no orphan strings key.

**Spectators (roster open)**: joiner → `waitingSpectator`, players/numPlayers, **smaller team**,
that team's score (not `currentMinScore`, same reasoning as One Word), `showScore`, `showRole`,
highlights + layout, **and one Meld token of their own** appended to the team's Meld list. Both
transitions re-read the team lists, re-park a guesser pointer whose player left, and **drop Meld
entries of players who left** (`intersect(melds, team)`) so a phantom token can't keep a team
"alive". Transitions fire only at the trailing "Change players" group, i.e. between words.

## Deviations from the brief / Sync, and things I could not verify without a call

1. **3 validator warnings kept on purpose**: `createInput` fires with the widget visible (clue,
   guess, steal guess) so the clue history stays on screen while people type — One Word / Enigma
   precedent. Both votes, both host judgements and the play-again vote do hide the widget
   (their questions carry the clues, pool counts and Meld holders). `HIDE_WIDGET_ON_INPUT = True`
   → 0 / 0.
2. **Word limit is "at most N words", not "exactly N"** (the brief says exactly; Sync says the
   token number is the WORD LIMIT). Forcing a 2-token clue to be exactly two words would punish
   the only team with 2s left. One-line change in `Clue verdict` if you want "exactly".
3. **Token vote = one first-click vote** instead of a per-teammate spend/pass vote; the guesser
   is folded into the same vote from the second clue on and any click by them = "guess now"
   (the guesser cannot be filtered to a different target list inside one vote). "Guess now" is
   not offered before the first clue (Sync: at least one token per word).
4. **Meld eligibility is per vote, not per voter**: `Meld` / `SUPER MELD` appear if any eligible
   player holds one; a holder-less click falls back to a pool 1 → 2 → guess. The question lists
   who holds a Meld.
5. **Steal token is a team majority vote** with token choice (`get_all_votes`, 20 s, ties resolved
   1 → Meld → 2, "Let it go" only wins outright); the steal guess is typed by that team's on-deck
   guesser rather than a `scope: "team"` input (unverified semantics, and it would include
   everyone). Sync's "the other team can discuss" happens on voice.
6. **Illegal clue kills the word with no steal** (Sync: the offender "forfeits that word and any
   used tokens"). An empty clue (AFK cluer) costs the token but the word goes on.
7. **Timeout before the first clue burns a token** and forces a blind guess (not in Sync) — an
   anti-stall rule, see above.
8. **Legality scan for two-word clues** checks "clue contains the word" over the whole clue and
   "word contains clue-word" only for the clue's first and last word (3+ letters). Sync's other
   restrictions (translations, sound-alikes, gestures) are left to the table.
9. **Tiebreak** follows Sync (one-word, no tokens, no steal) but a hit is scored as +1 so the
   final score shows the winner; "any team member can give the clue" = a one-target first-click
   vote among the cluers.
10. **No cooperative mode** (Sync's < 4 players variant); `minPlayers` is 4.
11. **Keep scores** refills every token (Sync has no play-on rule).
12. Unverified in the engine but pattern-backed (all inherited from One Word's list, still
    untested there): `prevPlayer`; `substring` with cached/computed start+end; `setDeckLabels`
    with `""`; `createInput` `maxCount`/`lowerCase`/`options.restrictedWords` together;
    `emptyImage` on a widget deck; `createCard` `background`/`textColor` via `computed`.
    New in this build: `createVote` `terminationCondition: get_needed_votes` + `neededVotes: 1`
    with a `duration` (prod trivia uses the pair without a duration; Buffalo uses it with a
    duration on `selectCentralWidgetDeck`); `targets` supplied as a **cached computed list**
    with a `pollVoteTargetsOptions` dict holding more keys than are offered (Hostile Takeover
    does the same); `getVotersByAnswer` on an answer nobody chose / that was not offered
    (assumed `[]` — Contour on prod reads it the same way, Hostile Takeover appends a fallback
    as I do); `checkIfSingle` passed via `computed` (payload merge is universal; if it is
    ignored the character scan still catches multi-word clues); `removeElement(list, index)`
    removing exactly one entry; `intersect` keeping duplicates (if it de-duplicates, a player
    with two Melds loses one on a roster change — cosmetic); `randomElement` on a team list.
13. Clue-card text is `fontHeightPercentage 10`; a two-word clue of 20+ characters may need 8.
14. `isAnnounceOnly` audit: one remains, deliberately — the 1-s "Anna's clue: SPIKY" history
    line after each clue (the clue is on the board card and in the next vote/guess question).
    Every other notification is a real pop-up.
15. No memory note written (the deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), teams-set, game start (4 s), word start (4 s public + 5 s private to the cluers), announce-only clue line, no-clue / illegal / burn notices (only when they happen), one word-result card, out-of-tokens / tiebreak / still-tied (state changes only), keep, winner.
- feedback_animatebox_empty_list → ✓ the single `animateBox` is skipped unless a team scored; `scorerList` is then a whole team.
- feedback_showscore_usage → ✓ once in beforeLoop; re-called only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate; `winnerName` from the two team totals with an explicit tie (only reachable via I'M SO DONE mid-tiebreak).
- feedback_default_team_colors → ✓ Red `#D83232` top, Blue `#4EC1D0` bottom.
- feedback_game_naming → ✓ rethemed to Mind Meld; own copy, own art, own word bank; Sync's text/cards not reproduced.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the host votes.
- feedback_startclip_is_for_recording → ✓ `startClip` per game, `endClip` before the play-again vote and in postGame.
- feedback_staging_upload_method → ✓ open API PATCH to ptr, round-trip verified; try.ludio.gg untouched.
- feedback_describe_required_fields → ✓ five keys, "Mind Meld Overview", `4-12` both fields, `5 mins/round` = `timePerRound`.
- feedback_describe_popup_no_bold → ✓ none.
- feedback_card_game_required_setup → ✓ widget decks public, `changeLayout VERTICAL`; no hands so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate — own violet board instead of wood (no cards are held).
- feedback_getcardfield_vs_getobjectfield → N-A no card fields are read.
- feedback_end_of_round_three_option_vote → ✓ Emeralds vote verbatim (hoisted labels, literals kept in svc).
- feedback_spectator_to_player_checklist → ✓ score, role (smaller team), lists, guesser pointers, Meld token, highlights, layout; no cards to deal.
- feedback_no_parallel_for_action_loops → ✓ the clue loop is a bare `[]` with `isActionLoop` set in its always-run last group.
- feedback_posthandlers_and_duration → ✓ no postHandlers; single-actor inputs use the `allConnectedUsers` 1-s fallback.
- feedback_widget_hide_around_votes → ✓ removeWidget/restoreWidget around the token vote, the steal vote, both host judgements and the play-again vote.
- feedback_voteresult_shape → ✓ every vote result goes through a temp var + explicit `selectElement(append(...), 0)`; nothing indexes `lastActionResult.voteResult.0`.
- feedback_parallel_block_patterns / cards_vs_votes → ✓ no parallel blocks; text inputs + short option votes.

## How to play-test it (Ankit)

1. ptr → New call → "Mind Meld" → 4+ players (bots fine) → Start. Expect the violet/mint welcome with the banner, the tutorial mixVote, then the host's "First guessers" vote (pick 2; also try 1 or 0 — it should pad and still split Red top / Blue bottom, "Teams are set" naming everyone with the token counts). The board should show two token cards ("1: 6  2: 4  Meld: N", the smaller team one Meld richer), "Red 0 - Blue 0" and eight "?" slots.
2. Word 1: "Word 1 - Red guesses" names the guesser (role badge "Red Guesser"); every other Red player gets the private "The word is X" card; the Red cluers get the "Who clues?" vote (widget hidden) with 1-word / 2-word / Meld / SUPER MELD — no "Guess now" yet. Let it time out once: "Red let the clock run out", a 1 token disappears from the card, the guesser gets a blind 20-s guess.
3. Click "2-word clue": that player gets the 30-s clue box (limit 2 in the question); type three words → "Illegal clue!" and the word dies (token gone, no steal). Next word, type a legal clue: it lands in slot 1 in red labelled "Name - 2", the token card drops a 2, and the next vote now includes "Guess now" and the guesser — and the previous cluer is NOT asked. Check the guesser clicking any token option just opens their guess box (nothing spent).
4. Super Meld: as the first clue click SUPER MELD (gold card, "Name - SUPER MELD"), no further vote, straight to the guess; a hit shows "+2". Then a miss: the whole Blue team gets the 20-s "Steal?" vote (only tokens they have, plus "Let it go"); "Steal with a 1" → Blue's on-deck guesser types one guess; a hit reads "Blue steal it: X!" +1 and the Blue token card drops a 1. Near miss (same first three letters) → the host's "Count it?" vote, for both the main and the steal guess.
5. Run one team dry (or lower `ONES`/`TWOS` in the generator): "Red is out of tokens - Blue keeps playing", then Blue takes every turn until "Both teams are out of tokens" → Reset / Keep / I'M SO DONE. Engineer a tie to see "Tokens gone - it's a tie!": each team gets a one-word tiebreak word (vote shows only "Give the clue", no steal), and the game ends the moment one pair of words separates the scores.
6. "Keep scores" should announce "Playing on!" and refill both token cards; "I'M SO DONE" ends with "Team Red wins!" (or Blue / tie) and the final score. Mid-game, have a spectator join and a Meld holder leave between words: the joiner lands on the smaller team with that team's score and a Meld of their own (count on the card +1), the leaver's Meld disappears, and the next word still names a valid guesser.
