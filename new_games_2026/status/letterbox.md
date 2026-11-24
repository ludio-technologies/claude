# Letterbox — build status (2026-09-20)

Retheme of Lingo / Wordle. 2–12 players in two teams (Red vs Blue), 4 mins/round, tags
`played in teams, word game, filler`. Built on One Word's 2-team skeleton (`scripts/one_word/`)
with the standard kit (tutorial mixVote from `templates/enigma.json`, play-again vote from
`templates/emeralds.json`); Knockout was read for its letter-card widget conventions
(`ratio "1"` square cards, public per-cell decks) but nothing else was lifted from it.

## Where it is

| | |
|---|---|
| Staging setup | `8bba4f80-214b-4bf6-8521-7a60cb81a53a` on https://ptr.ludio.gg — name now **Letterbox** (was "Letterbox (WIP)"), type FULL |
| Deck | **none** — the grid is built at runtime from `createCard` tiles whose `cardImage` is a Cloudinary URL (Frantic / Sketchophone / Caption Contraption pattern), so there is no `letterbox_cards.json` and nothing under `/api/deck` |
| Game JSON | `game_jsons/letterbox.json` — **0 errors / 1 warning** (template baseline `templates/knockout.json`: 0 / 18). The one warning is One Word's deliberate kind, see Deviations #1 |
| Describe JSON | `game_jsons/letterbox_describe.json` — 0 / 0 (baseline `knockout_describe.json`: 0 / 1); url `dist_cards` |
| Generators | `scripts/letterbox/gen_letterbox_assets.py` (Pillow art + 79 letter tiles + Cloudinary upload, run with `/usr/bin/python3`), `gen_letterbox.py` (bank → game JSON), `push_letterbox.py` (raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only; snapshots in `scripts/letterbox/staging_snapshots/`) |
| Content bank | `new_games_2026/content/letterbox.json` — all 600 words loaded into `strings.Default.wordBank` (flat list); a shuffled working `pool` is consumed without repeats and reshuffled from the bank when dry. The strings bank is never written |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/letterbox/`, all Pillow-generated flat colour, no third-party art; every one of the 84 uploads verified live == origin by sha1):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/letterbox/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/letterbox/wallpaper.jpg
- board (central-widget background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/letterbox/board.jpg
- role avatars — `.../letterbox/red_avatar.png`, `.../letterbox/blue_avatar.png`
- **letter tiles** — `.../letterbox/g_a.png … g_z.png` (green), `y_a … y_z` (yellow), `x_a … x_z` (grey), `blank.png` (empty cell). 400×400 rounded squares, white Arial Black letter. Contact sheet: `scripts/letterbox/letterbox_art/contact_sheet.png`

## Tiles: Pillow images, not text cards (my call)

Each grid cell is a public `createCustomDeck` (`cell_<row>_<col>`, `counter:false`,
`emptyImage` = the blank tile) in a `[6,5]` `createGenericCardWidget` (`ratio "1"`, dark board).
A guess row is five `createCard`s with `computed.cardImage =
formatString(strings.fmtTileUrl, "<colour>_<letter>")` — colour and letter are both in the
URL, so there are no deck copies to manage and no per-letter card counts. Text cards with
coloured backgrounds would have worked too, but the tiles read like a Wordle board at a glance.

## Feedback algorithm — exact Wordle duplicate handling (no simplification)

Per guess, in one `saveValueInCache` (`colour_entries()` in the generator):
1. `g0..g4 = substring(guess, i, i+1)`; `s0..s4` cached at word start; `secretChars = [s0..s4]`.
2. `green_i = equals(g_i, s_i)`.
3. `greenChars` = the green letters; `left0 = trueSubtract(secretChars, greenChars)` — the
   secret's remaining letters as a **multiset** (`trueSubtract` removes exactly one copy per
   element, per the Basic Selectors doc).
4. Left to right: `y_i = NOT green_i AND contains(left_i, g_i)`;
   `left_{i+1} = ifElse(y_i, trueSubtract(left_i, [g_i]), left_i)`.
5. `c_i = green ? "g" : yellow ? "y" : "x"`, `tile_i = "<c>_<g>"`; `solved = AND(green0..4)`.

So a second copy of a letter is grey when the secret has only one, and greens are consumed
before yellows — the NYT rule. Worked example (secret APPLE, guess PUPIL): greens {P@2};
left0 = [a,p,l,e]; P@0 yellow (left1 = [a,l,e]), U grey, P@2 green, I grey, L yellow → y x g x y.

## What a game does

**Setup (beforeLoopActions)**: wallpaper → init → welcome (host `formatString`) → tutorial
mixVote → **host picks team Red** (`createVote target_point`, up to numPlayers−1 answers, fewer
allowed; picking nobody or everybody = random halves; everyone else is Blue) → `setRole`
red/blue → team lists via `getPlayersFromTeam` → typist pointers parked on each team's **last**
member (so the first `nextPlayer` lands on the first) → highlights (#D83232 / #4EC1D0) +
`changeLayout HIGHLIGHT/VERTICAL` → `showRole` → `showScore` → "Teams are set" card.

**gameLoop — one iteration = one guess** (flat, no nested loops):
1. *Tutorial* (5 learner cards, ends `tutorial:false`) → *Create board* (once): 30 cell decks +
   hidden `discard` + the `[6,5]` widget. **Row 0 is the hint row** (letters known so far);
   rows 1–5 are the guesses.
2. *New round* (`wordsThisRound == 0`): `startClip`, "Round N" card.
3. *New word*: draw from `pool` (refill+shuffle from `wordBank` when empty), cache `s0..s4`,
   `wordNumber++`, Red starts odd words / Blue even; clear rows 1..`rowsFilled` and the
   previously shown hint tiles (`moveCards` → discard, each guarded so an empty cell is never
   moved); `known = [s0,"","","",""]`; render the hint row (only cells that are known and not
   yet shown get a green tile); "Word N - Red goes first / starts with S / Anna types first".
4. *Guess*: advance the active team's typist (`nextPlayer`, other team's pointer untouched),
   roles `redGuesser`/`blueGuesser` ("Red Typist"), `createInput` 30 s (1 s if disconnected;
   `checkIfSingle`, `lowerCase`, `maxCount 12`; question shows "Known so far: S _ A _ _" and
   "guess k of 5"). `valid` = exactly 5 chars, each in `alphabet`. `attempt++` only if valid.
5. *Colour row* (valid): the algorithm above, five tiles into `cell_<attempt>_<i>`,
   `rowsFilled = attempt`, greens merged into `known`, hint row refreshed, success sound if
   solved else a click; `turnOver` when 5 rows used without solving.
6. *Invalid guess* (blank / timeout / not 5 letters): "\"abcdef\" is not five letters" or
   "No guess from Anna", failure sound, `turnOver` (Lingo rule: an invalid word ends the turn).
7. *Solved*: `points = 10 − attempt` (9..5) to the active team, `updateScore` sets every member
   of both teams to their team total, `animateBox winner`, "Anna got it: SHARK! Red solved it on
   row 3 for 7 points. Red 7 - Blue 0".
8. *Word dead* (turn over and the word had already passed): "Nobody got SHARK!", nobody scores.
9. *Pass the word* (turn over, first time): `passed`, flip team, **one random unknown position
   revealed** into `known` (`randomElement` of the unknown indices — never empty while unsolved),
   rows 1–5 cleared, hint row refreshed, gong + "Red is out - over to Blue! Blue gets the word
   with a free letter. Known so far: S _ A _ K. Five fresh guesses, starting with Bob."
10. *Word end*: `wordsThisRound++`, `roundOver` after `WORDS_PER_ROUND = 2` words.
11. *End round?* (`checkWinCondition`): `endClip`, widget hidden, the Emeralds host vote
    (Reset / Keep / I'M SO DONE), widget restored, `winnerName` = red/blue/tie when DONE.
    *Reset scores* zeroes both teams; *Round end* bumps `roundNumber`, caches `currentMinScore`;
    *Change players* carries both spectator flags.

**Win**: `winCondition {red, blue, tie}` on `winnerName`; `winnersInfo.userIds` = the winning
team's ids (everyone on a tie). PostGame: "Team Red wins!" / "Team Blue wins!" / "It's a tie!"
with the final score and the banner, then `endClip`.

**Strings**: every player-facing string is in `strings.Default` (52 keys incl.
`bannerImg`/`wallpaperImg`/`fmtTileUrl`, all vote target lists + options, team names/colours,
`wordBank`); zero per-action colours; `visualSettings` = near-black `#121214` / white / green
`#538D4E`. Cross-check: no cached reference without a writer, no orphan strings key, no strings
key that is also a cache write target.

**Spectators (roster open)**: `turnSpectatorToPlayerActions` = newPlayer ← `waitingSpectator`,
players/numPlayers, join the **smaller team** (`setRole`), score = that team's current total,
`showScore`, `showRole`, highlights + `changeLayout`. Both transitions re-read the team lists,
re-park a typist pointer whose player left onto the team's last member, and recompute
`activeTeamList`. Transitions fire only at the trailing "Change players" group (between guesses).

## Deviations from the brief / spec, and things I could not verify without a call

1. **1 validator warning kept on purpose**: the guess `createInput` fires while the central
   widget is visible. The grid IS the game — hiding it while the typist types would remove the
   feedback exactly when it is needed. One Word ships the same warning ×4; Enigma's prod
   baseline has 6.
2. **Rows and passing**: read the spec as Lingo — a team-turn is up to 5 rows; the word passes
   only when the team is *out* (5 misses, or an invalid guess: wrong length, non-letters, blank
   or timeout), and the second team also gets 5 fresh rows. If both fail the word is dead. The
   6th grid row is the hint row (given first letter + greens found + the free letter), which
   is also what carries over on a pass — so the receiving team keeps everything the first team
   learned, plus one free letter. If Ankit wanted "every single miss passes the word", change
   `turnOver` in the *Colour row* group to `NOT(solved)`.
3. **Scoring** "+10 minus 1 per row used" = `10 − attempt` → row 1 = 9, row 5 = 5 (rows restart
   at 1 for the receiving team; no extra penalty for the free letter).
4. **Round = 2 words** (Red starts word 1, Blue word 2), then the host vote. "Keep scores"
   just plays another 2-word round; there is no target score.
5. **Typist rotates per guess** within the team (not per word), so everyone types in a
   4-player team-turn; teammates confer aloud. A `scope:"team"` input was avoided (semantics
   unverified).
6. **Any 5 letters are accepted** (spec) — no dictionary check. The engine has an
   `isRealEnglishWord` selector (in the validator's table, unused by any shipped game); flip
   `valid` to include it if Ankit wants real words only.
7. **Solo/Wordle mode not built** (spec: "only if cheap" — it is not: private grids would need
   per-player notifications or per-player widgets).
8. **Late joiners get their team's score**, not `currentMinScore` (team game, cameras must
   match); `currentMinScore` is still cached at round end per the checklist.
9. Team-empty edge: if every player of one team leaves, `nextPlayer` on an empty list is
   uncharted (One Word carries the same note). A 1-player team simply types every guess.
10. **Unverified-in-engine but pattern-backed**: `trueSubtract` (Rainbow Blackjack uses it with
    card names; doc says "remove exactly what is in list2, no more"); `substring` with preset
    start/end on a possibly-short string (a 3-letter guess makes `g3`/`g4` empty — expected ""
    not an error, JS-style); `contains(list, "")` false; `equals` on `""`; `createCard.ratio: 1`
    with a square `cardImage` (Frantic uses 0.77); `emptyImage` on 30 widget decks (Expired /
    One Word use it); `createVote.answersQuantity` passed via `cached` (payload merge is
    universal); `randomElement` on a cached list; `createCard` with `preset.deck` literal plus
    `computed.deck` formatString on other cards (One Word does the computed form).
11. Inherited from One Word (unverified there too, none of waves 1–2 play-tested): `createInput`
    `checkIfSingle`/`lowerCase`/`maxCount` together; `setRole` with a cached scalar `playerId`;
    the `nextPlayer` pointer scheme; the hoisted-kit forms of the tutorial mixVote and Emeralds
    vote (validator-approved).
12. `isAnnounceOnly` audit: **not used anywhere** — every notification is a real pop-up.
13. No memory note written (the deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), teams-set, round card (4 s), word card (5 s), solve/pass/dead/invalid cards (the payoffs), winner. No per-guess pop-up — the grid and a click sound carry it.
- feedback_animatebox_empty_list → ✓ the only `animateBox` targets the team that just solved (non-empty by construction).
- feedback_showscore_usage → ✓ once in beforeLoop; re-called only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate; `winnerName` from the two team totals with an explicit tie.
- feedback_default_team_colors → ✓ Red `#D83232` top, Blue `#4EC1D0` bottom.
- feedback_game_naming → ✓ rethemed to Letterbox; own copy, own art, own word bank (not NYT's list).
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the team vote.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` before the play-again vote and in postGame.
- feedback_staging_upload_method → ✓ open API PATCH to ptr, round-trip verified; try.ludio.gg untouched.
- feedback_describe_required_fields → ✓ five keys, "Letterbox Overview", `2-12` both fields, `4 mins/round` = `timePerRound`.
- feedback_describe_popup_no_bold → ✓ none.
- feedback_card_game_required_setup → ✓ widget decks public, `changeLayout VERTICAL`; no hands so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate — own dark board instead of wood (no cards are held).
- feedback_getcardfield_vs_getobjectfield → N-A no card fields are read.
- feedback_end_of_round_three_option_vote → ✓ Emeralds vote verbatim (hoisted labels, literals kept in svc).
- feedback_spectator_to_player_checklist → ✓ score, role (smaller team), lists, typist pointers, active team list, highlights, layout; no cards to deal.
- feedback_no_parallel_for_action_loops → ✓ no loops at all (flat gameLoop).
- feedback_posthandlers_and_duration → ✓ no postHandlers; the single-actor input uses the `allConnectedUsers` 1-s fallback.
- feedback_widget_hide_around_votes → ✓ removeWidget/restoreWidget around the play-again vote (the guess input deliberately keeps the grid, #1).
- feedback_voteresult_shape → ✓ the team vote reads the full `voteResult` list (a list is what it needs); nothing indexes `lastActionResult.voteResult.0`.
- feedback_parallel_block_patterns / cards_vs_votes → ✓ no parallel blocks; one text input per guess.
- Eager-evaluation trap → ✓ every `ifElse` branch is safe unconditionally (pointer advances have no side effects; `randomElement` only runs on a non-empty list; `substring` on short strings yields "").

## How to play-test it (Ankit)

1. ptr → New call → "Letterbox" → 2+ players (bots fine, 4 is ideal) → Start. Expect the dark/green welcome with the banner, the tutorial mixVote, then the host's "Pick team Red" vote — click one or two players (also try picking nobody: random halves). Red top / Blue bottom with the "Teams are set" card naming everyone.
2. Word 1: the 6×5 grid of blank tiles appears with the word's first letter as a green tile in the top-left cell; the "Word 1 - Red goes first" card names the first typist, who gets the 30-s box showing "Known so far: S _ _ _ _". Type a 5-letter word: the second row should fill with green/yellow/grey tiles for exactly those letters, any new greens also appear in the top row, and the next Red player gets the box ("guess 2 of 5").
3. Duplicate letters: with a word like APPLE known (peek at the hint row / cheat by watching the tiles), guess PUPIL — expect yellow-grey-green-grey-yellow. Guess a word with two copies of a letter the secret has once: the second copy must be grey.
4. Type a 4- or 6-letter word (or let the timer run out): "not five letters" / "No guess from X", gong, "Red is out - over to Blue!" — rows 1–5 clear, a new green letter appears in the top row, and a Blue player gets the box. Five wrong guesses should do the same. If Blue also runs out: "Nobody got SHARK!" and word 2 starts with Blue.
5. Solve on row r: success sound, "Anna got it: SHARK! ... row r for 10−r points", every Red camera shows the team score. After word 2 the Reset / Keep / I'M SO DONE vote; "Keep scores" starts "Round 2" with the totals intact, "Reset scores" zeroes the cameras.
6. "I'M SO DONE" ends with "Team Red wins!" (or Blue / tie) and the final score. Mid-game, have a spectator join and a typist leave between guesses: the joiner lands on the smaller team with that team's score and the next guess still names a valid typist.

## Revamp (2026-10-05, Ankit's play-test; on staging, awaiting his test)

Supersedes the hint row, first letter, free letter, per-guess typist rotation and pass-on-fail above.

- Host picks the mode in beforeLoop (createVote, untimed; isCollab = isTargetGotMajority Collaborative). Collaborative: everyone role player (team all), redTeam = everyone, blueTeam = []. Competitive: host picks Red as before.
- One typist per team, picked once (Pick typists, gameLoop pass 0, before the board): Lucky Letters' ME! vote, neededVotes 1, untimed, random if nobody clicks; roles typist / redGuesser / blueGuesser. A leaving typist hands over to the team's first player.
- Grid [6,5], six guess rows, nothing revealed. Competitive alternates the team after EVERY guess (valid or not) on the shared grid. Word dead at 6 rows or 12 turns. Points = 7 - row.
- Keyboard: deck letterbox_cards (staging 83b59407, 104 names k_/x_/y_/g_ x 12 copies, type key, rank = QWERTY). New word: recall all keys, deal 26 black per player (repeat), showAllPlayersHands. After a valid guess: keys dict upgrades (rank k<x<y<g), oldNames/newNames of the changed letters, one recallCards from everyone, one dealDeck per player. Joiner gets current_key_names(); leaver's keys recalled. Image row 140 transparent.
- New art: k_a..k_z black tiles only (Lucky Letters on prod uses the g_* tiles - never re-upload all).
- Validator: 0 errors, 3 warnings (showAllPlayersHands and the image row on a 6-row grid - both asked for; input with the grid visible - kept on purpose).
- Unverified: dealDeck cardNames with duplicate-named copies (one per name, Lucky Letters' proven pattern); recallCards cardNames list from every hand; setCachedObjectFieldValue on a createDict keys object.

## Second play-test (2026-10-05; on staging)

- minPlayers 1: one player skips the mode vote and plays collaborative. Teams are always random (the host pick-Red vote is gone; a pick-your-teams variant can come later).
- Host Timed / Untimed vote after the teams (isTimed). Timed: redClock / blueClock = 180 s per word; the guess input's duration = the active clock and its svc reads getRemainingTimer(lastActionId) back into the clock (Phantom Ink pattern); clock < 1 = Out of time: the team loses the word (competitive: the other team scores the next row's value, min 1; collaborative: nobody). Untimed = a 600 s cap per guess.
- Every guess starts with the turn Lottie (cat typing) on the typist's camera. A solve = Congrats jingle (CC0, Fupicat) + party-popper Lottie, delay 2 (gen_letterbox_media.py). No image row.
- Validator: 0 errors / 3 warnings (showAllPlayersHands on a 6-row grid; the timed and untimed inputs with the grid visible - both on purpose).

## Split into two games (2026-10-05; on staging)

- Letterbox (8bba4f80) = collaborative only, 1-12. Betterbox = competitive only, 2-12: NEW staging setup 2e32d534-b636-4ad1-9134-9991f1c8ee4b (admin Copy of Letterbox, renamed by the describe PATCH). One generator: gen_letterbox.py builds both (MODE collab / comp; isCollab fixed per game); push_letterbox.py pushes the shared keyboard deck + both setups; betterbox_cards.json is a copy of letterbox_cards.json (validator file pairing).
- Typists: Check typists + Pick typists run every pass; a team whose typist is missing (start, left, reshuffled) gets the ME! vote before the next guess (widget hidden around it once the board exists). No automatic hand-off any more.
- Betterbox end vote: Reset scores, shuffle teams / Keep scores, keep teams / I'M SO DONE (Interference labels; validator exception extended to betterbox.json). Reset re-deals random teams, re-highlights, clears both typists.

## 2026-10-05 (round 3, Ankit play-test) — both games on staging, read-back match
- The guess is PLAYED as five letter cards (playCards min/max 5, checkIfValid - the engine only takes a real
  word; overrideSpellCheck deliberately omitted, as in knockout_ai). Letters read with getCardField inside the
  playCards svc. Untimed = a copy of the action with NO duration; timed copy has duration = team clock and
  postHandler playMultipleCards (a timeout auto-plays 5 cards, voided as out of time).
- Typist holds 5 copies of each letter: deck now 520 names (<c>_<l> x12, <c>_<l>_2.._5 x2), strings.keySuffix.N
  maps a name to its copy via listByDictionary. Typists are re-dealt whole after every guess ("Re-deal typists");
  everyone else swaps changed letters. Any typist change re-deals every hand (dealKeys).
- Letterbox copy has no "team"; hand strip = board image (visualSettings.cardHandBackgroundImage); bots: aiBotContext
  on the playCards (review_bots 'letterbox' no longer used).
- UNVERIFIED: a 130-card hand's look/perf; checkIfValid without overrideSpellCheck; untimed + disconnected typist
  stalls until they drop to spectator.
- SUPERSEDED same day: card piles (Ankit: "use setCardsPile"). Piles group by card NAME, so the per-copy names
  are gone: deck back to 104 names, 20 copies each (2 typists x 5 + 10 others). A typist is dealt the 26 current
  names five times (deal_keys). "Card piles" group: setCardsPile for all 104 names once, first loop, before any
  deal (Picky Eaters' placement) - a typist sees 26 piles with counts.

## 2026-10-05 (round 4) — REVERTED the cards (Ankit: clunky). Both games: typed createInput again, with
  checkIfValid (real words only, overrideSpellCheck dropped); timed + untimed copies, untimed has NO duration;
  no keyboard hand, no deck, no image row, no "Your keyboard" tutorial card / rule. Letterbox copy has no
  "team"; Letterbox / Betterbox banners split (betterbox_banner.png). The letterbox_cards deck is unused now.

## 2026-10-05 (round 5) — both on staging, read-back match
- End of round: the host clicks the top-left tile (selectCentralWidgetDeck on cell_1_0, untimed, pulse) before
  the play-again vote, so people can look over the words.
- Betterbox: a team of 2+ gets a breakout room for its turn - createConversationGroup (Interference's preset,
  members activeTeamList, 🔴/🔵 indicator, roomId = lastActionId) before the input, destroyConversationGroup after.
  UNVERIFIED: lastActionId after createConversationGroup is the room id (Hungarian Mafia relies on it, live).

## 2026-10-05 (round 6) — both on staging, read-back match
- No timed/untimed vote. Letterbox: untimed only, no reminder sound on the input, WORDS_PER_ROUND 1 (host's
  look-then-vote after every word; the board clears only at the next word). Betterbox: 30 s per turn
  (connected_duration), a timeout passes the turn with no row used; team clocks + "Out of time" group removed.
- Bots: aiBotContext on the input with a computed goal - botPattern ("_ _ A _ E", greens by position) and
  botHistory ("CRANE = C gray, R yellow, ..."), rebuilt in Colour row, reset per word. review_bots 'letterbox' dropped.
  formatStrings kept to <= 5 placeholders.

## 2026-10-05 (round 7) — both on staging, read-back match
- No createCard during play: the board tiles are cards of letterbox_cards (g_/y_/x_ x 20) in a hidden `tilePool`
  (createDeck set keys), MOVED into the cells (moveCards cardNames [tile], qnt 1) and moved back at a new word.
- The reminder after each coloured row (and its automatic 2 s gap) is gone - it was the sound heard right before
  the typing-cat animation.

## 2026-10-05 — LETTERBOX ON PRODUCTION `cc5fd69a-63c9-48eb-8c94-336f41bd9fa4` (Ankit's call)
- Deck letterbox_cards promoted first (same id `83b59407`), then the setup; tags word game / collaborative / new;
  new summary. Future edits: PATCH the prod id. The generator keeps Letterbox's output byte-identical (all
  Betterbox-only logic is behind is_comp) - check `cmp` against the prod build after any generator change.

## 2026-10-05 — Betterbox board (staging)
- 4 x 10 board: Red's guesses in columns 0-4, Blue's in 5-9, each on its own next row (redRows / blueRows,
  teamRow, colOff). 8 guesses per word (4 per team), points = 9 - attempt; a full team's turn is skipped
  (teamFull); COMP_MAX_TURNS 16. 60 s turns. changeLayout percent 65. Background betterbox_board.jpg
  (dark red | dark blue, 2000x800).

## 2026-10-05 — BETTERBOX ON PRODUCTION `8fff05da-74d1-4f82-862f-06f124003947` (Ankit's call); tags played in teams / word game / new. Board artifact: new `betterbox` row, done.
