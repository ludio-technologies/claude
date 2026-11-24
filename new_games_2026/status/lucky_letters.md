# Lucky Letters — build status (2026-09-20)

Retheme of Wheel of Fortune. 2–12 players, **solo rotation** (every player is a contestant, the
turn passes clockwise), 5 mins/round, tags `word game, filler, push your luck`. Built on
Letterbox's skeleton (`scripts/letterbox/gen_letterbox.py`: the selector DSL, the tile grid of
per-cell public decks, the letter input, the hoisted kit) with Hot Streak's control-passing idea
reduced to a single `active` pointer, and Crowd Pleaser's create-in-stage → move-face-down →
`flipOverTopCard` reveal for the hidden letters. Solo vs teams: teams were **not** cheaper on the
Hot Streak base (team split, two pointers, team-input semantics are all extra), so solo it is.

## Where it is

| | |
|---|---|
| Staging setup | `3e89de8e-d034-4bdf-8978-9bba63e6cf2d` on https://ptr.ludio.gg — name now **Lucky Letters** (was "Lucky Letters (WIP)"), type FULL |
| Deck | **none** — the board is built at runtime from `createCard` tiles whose `cardImage` is a Cloudinary URL (Letterbox pattern), so there is no `lucky_letters_cards.json` and nothing under `/api/deck` |
| Game JSON | `game_jsons/lucky_letters.json` — **0 errors / 1 warning** (Letterbox's deliberate one, see Deviations #1; baselines: `letterbox.json` 0/1, `hot_streak.json` 0/0) |
| Describe JSON | `game_jsons/lucky_letters_describe.json` — 0 / 0; url `dist_cards`; `2-12`, `5 mins/round` = `timePerRound` |
| Generators | `scripts/lucky_letters/gen_lucky_letters_assets.py` (Pillow art + Cloudinary upload, `/usr/bin/python3`), `gen_lucky_letters.py` (bank → game JSON), `push_staging.py` (raw PATCH → describe PATCH → re-GET diff; `--dry`, `--verify`; snapshots in `scripts/lucky_letters/staging_snapshots/`), `verify_assets.py` (re-hash live vs origin) |
| Content bank | `new_games_2026/content/lucky_letters.json` — all 300 `{category, phrase}` loaded into `strings.Default.puzzleBank`, each with a build-time `layout` (39-char, word-wrapped and centred on the 3×13 board, lowercase, spaces = empty cells) and a `cat` key for the category tile. Never written; a shuffled working `pool` is consumed and refilled |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/lucky_letters/`, all Pillow-generated flat colour, no third-party art; all 31 verified live == origin by sha1 after the CDN caught up):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/lucky_letters/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/lucky_letters/wallpaper.jpg
- board (widget background, 13:4) — `.../lucky_letters/board.jpg`
- `back.png` (teal face-down tile = the deck `cardback`), `space.png` (faint empty cell), `clear.png` (transparent header slot)
- action tiles `act_spin.png`, `act_vowel.png`, `act_solve.png`; role avatar `avatar.png`
- category tiles `cat_phrase / cat_thing / cat_place / cat_person / cat_food_drink / cat_living_thing / cat_event / cat_occupation / cat_title / cat_around_the_house.png`
- wheel cards `wedge_100 … wedge_900.png`, `wedge_bankrupt.png`, `wedge_loseturn.png` (the 24-wedge wheel with the landed wedge under the pointer; registered as image aliases for the spin notification and used as the board's "current value" tile)
- **Revealed letters reuse Letterbox's green tiles** `images/zee_games/letterbox/g_a.png … g_z.png` (`strings.fmtLetterTileUrl`). Contact sheet: `scripts/lucky_letters/lucky_letters_art/contact_sheet.png`

## What a game does

**Setup (beforeLoopActions)**: wallpaper → init (143 vars incl. `wheel`, `alphabet`/`vowels`/
`consonants`/`nonLetters`, the 39 `L<i>` cell letters and 26 `P<i>` phrase chars, `starter`/`active`
parked on the **last** player so the first `nextPlayer` lands on the first) → host → welcome (host
`formatString`, banner) → tutorial mixVote → `changeLayout HIGHLIGHT/VERTICAL 45` → `showScore`
(score = banked points) → `showScore secondScore` ("Bank N" = this puzzle's bank).

**Board**: `createGenericCardWidget [4, 13]`, `ratio "1"`, dark board. Row 0 = header:
`cat` (category tile, col 0), `act_spin` / `act_vowel` / `act_solve` (cols 5–7, permanent image
cards), `wedge` (col 12, the last spin), transparent pads elsewhere. Rows 1–3 = `cell_0 … cell_38`,
each a public `facedown` deck with `cardback: "back"` and the faint `space` empty image.

**gameLoop — one iteration = one decision of the active player** (flat, no nested loops):
1. *Tutorial* (6 learner cards, ends `tutorial:false`) → *Create board* (once).
2. *New round* (first puzzle of a round): `startClip`, "Round N" card.
3. *Clear board* (`needNewPuzzle`): every letter cell of the previous puzzle, the category tile and
   the wedge tile → hidden `discard` (each guarded by the old `L<i>` / shown flags).
4. *New puzzle*: draw from `pool` (refill+shuffle from `puzzleBank` when empty); cache category /
   phrase / layout, `phraseChars` (letters only), `phraseLetters` (unique), `phraseKey`
   (`listToString`), letter/word counts, `L0..L38`, `P0..P25`; `called = []`; `starter` rotates and
   `active = starter`; `banks = createDict(players, 0…)` + everyone's secondScore → 0; **lay the
   board**: per letter cell `createCard` (green `g_<letter>` tile) into hidden `stage` then
   `moveCards qnt:1 facedown:true` into `cell_<i>`; category tile; 6-s "Puzzle N of 3: Category —
   21 letters in 4 words, Anna goes first".
5. *Turn setup*: `bank = banks[active]`, `canBuy = bank ≥ 250 AND a vowel is uncalled`,
   `allShown` (every phrase letter called), `options` = `[solve]` if allShown else
   `[spin, vowel, solve]` / `[spin, solve]`, `defaultDeck = options.0`, `boardDisplay`
   ("_ E _ _ E R   L A _ E") and `calledDisplay` ("B R S T" / "none yet"); roles `player` →
   everyone, `spinner` ("At the wheel") → active, `showRole`, gold highlight on the active player.
6. *Spin, vowel or solve*: `selectCentralWidgetDeck` on the header tiles (`decks: options`,
   `defaultSelect: defaultDeck`, 25 s / 1 s if disconnected, board stays visible). `choice` =
   `lastActionResult[active]`.
7. *Spin* (`choice == act_spin`): `wedgeObj = randomElement(wheel)` (24 dicts: 100×2, 200×2, 300×3,
   400×3, 500×3, 600×2, 700×2, 800×2, 900×2, bankrupt×2, loseturn×1); wedge tile onto the board;
   3-s card with the wedge image: cash → "Call a consonant - each one pays 500" (drum roll),
   Bankrupt → bank set to 0 (dict + secondScore), "Anna loses a bank of 1400. Over to Bob"
   (failure), Lose a Turn → "Over to Bob" (gong); `turnOver` for the two bad wedges, else
   `mode = consonant`.
8. *Buy a vowel* (`act_vowel`): bank −250 (dict + secondScore), `mode = vowel`. *Solve chosen*:
   `mode = solve`.
9. *Type* (not turnOver): ONE `createInput` whose title / question / `maxCount` (1 or 40) /
   duration (25 s or 40 s) come from `mode` (this is the single kept validator warning). Result
   lower-cased into `typed`.
10. *Resolve letter* (consonant / vowel): `validCall` = right kind AND not already called;
    `count` = `len(phraseChars) − len(listsSubtract(phraseChars, [letter]))`; `hit` = valid AND
    count > 0; consonant hit pays `spinValue × count` (dict + secondScore); every valid call is
    appended to `called` (so a missed letter shows in the list and is a repeat later, and a missed
    vowel is used up); `toReveal = [letter]` on a hit; `outcome` ∈ hit / miss / repeat / bad / none;
    `turnOver = NOT hit`.
11. *Resolve solve*: `guessKey = listToString(listsSubtract(stringToList(typed), nonLetters))`
    compared with `phraseKey` (case, spaces and punctuation ignored, spelling counts); solved →
    `prize = max(bank, 500)` added to the **score** (`updateScore delta`), everyone's secondScore →
    0, `toReveal` = the unrevealed phrase letters, `puzzleDone`; wrong / blank → `turnOver`.
12. *Reveal*: 39 `flipOverTopCard`s each skipped unless `L<i> ∈ toReveal` (0.3-s delay).
13. *Letter outcome* (4-s card): "T - 3 of them! Anna banks 1500 and keeps the turn" (success) /
    "No T in the puzzle" / "T was already called" / "\"E\" is not a consonant" / "No letter from
    Anna" + "Over to Bob" (failure). *Solved* (7 s): `animateBox winner` + clap, "Anna solved it:
    BETTER LATE THAN NEVER! Anna banks 1400 points (puzzle bank 1400, minimum 500)". *Wrong solve*
    (4 s): "\"BETTER LATE THAN EVER\" is not it - Over to Bob".
14. *Pass the turn* (turnOver): `active = nextPlayer(players, active)` — no extra pop-up, the
    outcome card already named the next player.
15. *Puzzle end* (solved): `puzzlesThisRound++`, `needNewPuzzle`, `roundOver` after 3, highlights
    off. *End round?* (`checkWinCondition`): `endClip`, widget hidden, the Emeralds host vote
    (Reset / Keep / I'M SO DONE), widget restored. *Reset scores* / *Round end* (`roundNumber++`,
    `currentMinScore`) / *Change players* (both spectator flags).

**Win**: `playersWinCondition` = `NOT playAgain` → `getPlayersWithMaxScore`; `winnersInfo.userIds`
the same ids; postGame = Emeralds "($1) wins!" / "share the win" notification (hoisted
`fmtWinnerLine` / `winsWord` / `shareWinWord`) with the `winner` gif, then `endClip`.

**Strings**: 63 keys in `strings.Default` (every player-facing string incl. `bannerImg` /
`wallpaperImg`, both URL templates, the two vote target lists + options, post-game copy,
`bankFormat`, `puzzleBank`); zero per-action colours; `visualSettings` = navy `#14213D` / white /
gold `#FCA311`. Cross-checks: no cached reference without a writer (validator), no orphan strings
key, no strings key that is also a cache write target, no undefined image alias.

**Spectators (roster open)**: `turnSpectatorToPlayerActions` = newPlayer ← `waitingSpectator`,
players/numPlayers, `active`/`starter` re-parked on the last player if their player left,
`banks[newPlayer] = 0`, `setRole player`, score = `currentMinScore`, secondScore 0, both
`showScore`s, `changeLayout`. `turnPlayerToSpectatorActions` = lists, pointer fix, layout.
Transitions fire only at the trailing "Change players" group (between decisions).

## Deviations from the brief / spec, and rules choices

1. **1 validator warning kept on purpose**: the letter/phrase `createInput` fires while the board is
   visible. The board IS the puzzle — hiding it while someone picks a letter defeats the game.
   There is only one such action (title/question/maxCount are computed from `mode`), so it is
   exactly Letterbox's profile. The spin/vowel/solve decision is a `selectCentralWidgetDeck` on
   header tiles (no vote, no warning, board visible).
2. **Solo rotation, so the tags are `word game, filler, push your luck`** rather than the brief's
   "played in teams" — a solo game must not carry the teams tag. Team mode not built (see top).
3. **2–12 players** (`minPlayers 2`) rather than 3–12: nothing in the mechanic needs three, and a
   2-player test call should not be blocked. One-line change if Ankit wants 3.
4. **Solve minimum of 500** (`SOLVE_MIN`): solving banks `max(bank, 500)` so a player who solves
   right after being bankrupted still gets something (the show's minimum-round rule). The spec
   says "banks the round total" and does not mention a floor; set `SOLVE_MIN = 0` to remove it.
5. **Vowel purchase is allowed at the start of a turn** (any of spin / vowel / solve may come first,
   as on the show), and only when `bank ≥ 250` and at least one vowel is uncalled. The VOWEL tile
   stays on the board but is simply not clickable when you cannot afford it (the prompt says so).
6. **A missed letter counts as called** (shows in "Called so far", repeating it later is a
   "repeat", a missed vowel cannot be bought again). A wrong-kind letter (vowel when a consonant
   was asked, or the reverse) and a blank/timeout pass the turn but are not recorded.
7. **Bankrupt zeroes only the active player's puzzle bank** (per-player banks, as on the show);
   other players' banks survive. Solving wipes everyone else's bank (they never scored it).
8. **Board is 3×13** (the bank's phrases need at most 3 rows at width 13; 1-line phrases sit on the
   middle row, 2-line on the top two); the widget is `[4,13]` with a header row. No used-letter
   strip — the called letters are in every prompt.
9. **Wheel**: 24 wedges, cash 100–900 in steps of 100 (weighted toward 300–500), Bankrupt ×2, Lose
   a Turn ×1; no Wild Card / Mystery / Express / Million wedges, no toss-ups, no speed-up, no
   bonus round (per spec).
10. **AFK**: the decision times out to `options.0` (SPIN, or SOLVE when everything is showing);
    the letter box times out blank → "No letter from X" and the turn passes. A disconnected
    player's timers are 1 s. If every player is AFK with all letters showing, the SOLVE prompt just
    rotates (as any game would).
11. Round = 3 puzzles then the host vote; no target score. `puzzlesThisRound` and the starter
    rotation persist across "Keep scores".

## Engine assumptions I could not verify without a call (none of waves 1–3 is play-tested yet)

Inherited from Letterbox: `createCard` with `cardImage` URL + `ratio: 1` on a square image;
`emptyImage` on widget decks; `substring` on a possibly-short string yields "" (the `P24/P25`
cells of short phrases, and `L<i>` never — layouts are exactly 39 chars); `equals` / `contains`
with `""`; `createInput` `lowerCase` + `overrideSpellCheck` + `defaultValue ""`; `setRole` with a
cached scalar `playerId`; the `nextPlayer` pointer scheme; the hoisted kit forms.
Inherited from Crowd Pleaser / Hot Streak: a card **created** by `createCard` then
`moveCards facedown:true` into a `facedown` deck shows the deck's `cardback`, and
`flipOverTopCard` then shows its generated face (Rat in the Kitchen does the move+flip with
imported cards on prod); `moveCards` out of a deck whose top card was flipped; `getObjectField` on
plain dicts from a strings list (Ballpark reads its bank items this way).
New here:
- `selectCentralWidgetDeck` with `cached.decks` (a computed option list) and `cached.defaultSelect`
  (a cached deck name); result read as `lastActionResult[active]` (Expired / Shark pattern).
- `stringToList` (chars of a string), `listsSubtract` removing **all** copies (the doc contrasts it
  with `trueSubtract`'s "exactly one copy"), `unique`, `createItemList`, `listToString` with the
  default delimiter used only for equality on both sides, and `maxValue` on a 2-element list.
- `setCachedObjectFieldValue` assigned back to `banks` each time (Expired / Hot Streak do this);
  the bankrupt wipe is computed as a plain value first so no dict write sits inside an `ifElse`.
- `createInput` `maxCount` passed via `cached`; `title` from a cached working var (`inputTitle`)
  rather than a strings key.
- A notification `image` given as a **computed** `formatString` resolving to an alias
  (`wedge_500`); Hot Streak does the cached form.
- `createCard` into a deck that already holds a card (the header tiles are created once and never
  replaced; `wedge` / `cat` are cleared before re-creation so each deck holds ≤ 1 card).
- `createDict(players, createItemList(numPlayers, 0))` as the per-player bank map.
- `flipOverTopCard` with `delay: 0.3` on up to ~20 cells in a row (the solve reveal).
- `highlightPlayers` with `preset.color` + `computed.listOfPlayers` (Expired's form).
- `isAnnounceOnly` audit: **not used anywhere** — every notification is a real pop-up.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), round card (4 s), puzzle card (6 s), the 3-s wedge card, one outcome card per decision (the payoff — the rest is flips and sounds), solve card, winner. No "your turn" pop-up: role badge + gold highlight + the prompt carry it.
- feedback_animatebox_empty_list → ✓ the only `animateBox` targets `[active]`, never empty.
- feedback_showscore_usage → ✓ both `showScore`s once in beforeLoop; re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no `playCards`.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate → `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A solo; the single highlight is the game's gold.
- feedback_game_naming → ✓ rethemed "Lucky Letters"; own copy, own art, own puzzle bank (no show wording, no "Vanna", no dollar signs).
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` before the play-again vote and in postGame.
- feedback_staging_upload_method → ✓ open API PATCH to ptr, round-trip verified; try.ludio.gg untouched.
- feedback_describe_required_fields / no_bold → ✓ five keys, "Lucky Letters Overview", `2-12` both fields, `5 mins/round` = `timePerRound`, fixed section names, `icon.png`, no `<b>`.
- feedback_card_game_required_setup → ✓ every widget deck `public`, `changeLayout VERTICAL`; no hands so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate: own navy board instead of wood (no cards are held).
- feedback_getcardfield_vs_getobjectfield → ✓ only `getObjectField` on dict objects (puzzle, wedge).
- feedback_end_of_round_three_option_vote → ✓ Emeralds vote verbatim (hoisted labels, literals kept in svc), host-only, after 3 puzzles.
- feedback_spectator_to_player_checklist → ✓ score (`currentMinScore`), secondScore 0, `banks` entry, role, pointers, both `showScore`s, layout; no cards to deal.
- feedback_no_parallel_for_action_loops → ✓ no loops at all (flat gameLoop).
- feedback_posthandlers_and_duration → ✓ no postHandlers; both single-actor actions use the `allConnectedUsers` 1-s fallback and a `defaultSelect` / blank default.
- feedback_widget_hide_around_votes → ✓ removeWidget/restoreWidget around the play-again vote (the letter input deliberately keeps the board, #1).
- feedback_voteresult_shape → N-A no `createVote` outside the kit; the deck click is read as `lastActionResult[active]`.
- feedback_parallel_block_patterns / cards_vs_votes → ✓ no parallel blocks; the 3-way decision is a board click, the letter is one text box.
- Eager-evaluation trap → ✓ every `ifElse` branch is safe unconditionally (no dict writes inside branches; `randomElement` only on the constant wheel; `listsSubtract`/`contains` with "" are no-ops).

## How to play-test it (Ankit)

1. ptr → New call → "Lucky Letters" → 2+ players (bots fine, 3–4 ideal) → Start. Expect the navy/gold welcome with the banner, the tutorial mixVote, then "Round 1" and "Puzzle 1 of 3: <Category> — N letters in M words, <first player> goes first". The board should show the category tile top-left, SPIN / VOWEL / SOLVE tiles in the top row, and the phrase as teal face-down tiles on rows 2–4 with faint empty cells around them; the first player should wear the "At the wheel" badge with a gold highlight and see "Bank 0" on every camera.
2. Click SPIN: a 3-s wheel card lands on a value (drum roll) and the same wheel appears in the top-right tile; the "Call a consonant" box (25 s) should show "500 per letter", the board as underscores and "Called: none yet". Type a consonant that is in the phrase: those tiles flip green, "T - 3 of them! X banks 1500 and keeps the turn", the camera shows "Bank 1500", and the same player gets the SPIN/VOWEL/SOLVE click again (VOWEL now clickable).
3. Type a consonant that is NOT in the phrase (or a vowel, or nothing): "No T in the puzzle" / "\"E\" is not a consonant" / "No letter from X" with "Over to Y", failure sound, and Y's badge/highlight. Then call the same missing consonant as Y: "T was already called". Check "Called so far" in the prompts lists misses too.
4. Click VOWEL with ≥ 250: the camera bank drops by 250, the "Buy a vowel" box appears; a present vowel flips and keeps the turn, an absent one passes. Confirm VOWEL is not clickable with a bank under 250 (the decks list excludes it) and disappears from the options once all five vowels are called.
5. Keep spinning until BANKRUPT (black wedge): the card says the bank is wiped, the camera shows "Bank 0", the turn passes; LOSE A TURN (white) just passes. Then click SOLVE and type the phrase sloppily ("better late than never", extra spaces, a stray apostrophe): the remaining tiles flip, clap + winner animation, "X solved it: BETTER LATE THAN NEVER! X banks N points (puzzle bank N, minimum 500)", the score lands on X's camera and every bank resets to 0. A wrong solve should say "\"...\" is not it" and pass the turn.
6. Puzzle 2 should clear the board and start with the next player; after puzzle 3 the Reset / Keep / I'M SO DONE vote (board hidden then restored); DONE ends with "X wins!" (or "share the win"). Mid-game, have a spectator join and a player leave between decisions: the joiner gets the current minimum score and "Bank 0", and the next decision still names a valid player.
