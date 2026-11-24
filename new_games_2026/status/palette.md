# Palette — build status (2026-09-19)

Retheme of Hues and Cues. 3–10 players, 4 mins/round, tags `word game, icebreaker, filler`. Built from the
`party_crasher` generator (big `GenericCardWidget` grid of custom decks, clicks via `selectCentralWidgetDeck`,
the standard kit in the validator-approved hoisted form) plus Dodgeball's per-player smart-parallel
`selectCentralWidgetDeck` block for simultaneous guesses. No cards are ever created: the board is 96 empty decks
whose `emptyImage` is the swatch, and every guess is a deck click.

## Where it is

| | |
|---|---|
| Staging setup | `d01ba6b9-8d53-4deb-a749-cf4fdf75fcd5` on https://ptr.ludio.gg — name now **Palette** (was "Palette (WIP)"), type FULL |
| Deck | **none** — 96 `createCustomDeck`s with `emptyImage` (no `palette_cards.json`, nothing on `/api/deck`; verified: no `palette*` rows) |
| Game JSON | `game_jsons/palette.json` — **0 errors / 0 warnings** (template baseline party_crasher.json: 0 / 0) |
| Describe JSON | `game_jsons/palette_describe.json` — 0 / 0; url `dist_cards` |
| Generators | `scripts/palette/gen_palette_images.py` (Pillow swatches + banner/wallpaper/board, Cloudinary upload, sha1-verified, `--sheet` writes a contact sheet), `gen_palette.py` (game JSON), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET diff; `--verify` for diff only; snapshots in `scripts/palette/staging_snapshots/`) |
| Content bank | none needed (colours only) |
| Push | PATCH raw 200, PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/palette/`, Pillow, flat colour, no third-party art; every URL version-less;
all 99 uploads sha1-verified against the live URL — the swatches are served as the original PNG bytes with **no
transform**, so no lossy compression touches the colours):
- 96 swatches 240×240 PNG (RGBA, rounded corners, coordinate label bottom-right) —
  `https://res.cloudinary.com/liars-club/image/upload/images/zee_games/palette/sw_<row>_<col>.png`, row 0–7 (A–H,
  pastel → deep), col 0–11 (12 hues, 30° apart). HSL: lightness `[0.92, 0.83, 0.73, 0.63, 0.52, 0.42, 0.32, 0.22]`,
  saturation 0.86. Image alias == deck name == `sw_r_c`.
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/palette/banner.png
- wallpaper 1600×900 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/palette/wallpaper.png
- board_bg 1500×1000 (neutral charcoal widget background so colours read true) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/palette/board_bg.png

Play: `https://ptr.ludio.gg/?setup=d01ba6b9-8d53-4deb-a749-cf4fdf75fcd5` (not opened by me — no live test, per brief).

## What a round does

1. **Round setup** — cue-giver = `players[gameLoopIndex % numPlayers]` (rotates); `guessers = players − cueGiver`;
   target = random swatch not yet used this game (`usedTargets`, falls back to all 96); `targetRow/Col` via
   `integerDivide`/`remainder` on its index; `guess1`/`guess2` dicts reset. The target deck gets the label
   "★ YOUR COLOUR" with `labelInspectors: cueGiver` (Concealment/Party Crasher's inspectors trick) so only the
   cue-giver sees the marker all round. 5-s round card to everyone ("Round N: X gives the cues"), then an 8-s private
   card to the cue-giver with the swatch image and its coordinate.
2. **Cue 1** — `removeWidget` → `createInput` (text, private, `checkIfSingle: true`, `maxCount` 40, 30 s / 1 s if
   disconnected, `image` = the target swatch so the cue-giver still sees the colour while the board is hidden,
   `defaultValue` "(no cue)") → `restoreWidget`. `cue1 = lastActionResult[cueGiver]`.
3. **Prepare guess 1** (repeat numGuessers) — precomputes `guesserLists[i] = [guesser]` and `guesserDurations[i]`
   (30 s, or 1 s if disconnected) keyed by index — the precompute-before-parallel pattern.
4. **Guess 1** (smart parallel, qnt numGuessers) — one `selectCentralWidgetDeck` per guesser on all 96 decks, question
   "X's one-word cue: "…". Click the swatch you think it is!", `defaultSelect` random swatch. The click is written
   straight into `guess1[guesser]` via `setCachedObjectFieldValue` (no shared scratch var).
5. **Mark guesses 1** (repeat) — each picked deck is labelled with the names of everyone on it (`deckLabels` dict,
   joined with ", "), its label inspectors reset to everyone, and it is ringed white — so the cue-giver sees the
   spread before the second cue, as in the board game.
6. **Cue 2** — same as Cue 1 without `checkIfSingle` (two words are a social rule; the question says TWO words and
   quotes the first cue). **Prepare guess 2 / Guess 2 / Mark guesses 2** — same as above into `guess2`.
7. **Score guessers** (repeat) — per guesser: Chebyshev distance of each guess
   (`max(|row−targetRow|, |col−targetCol|)`), points `max(3 − d, 0)` each (0→3, 1→2, 2→1), one `updateScore` per
   guesser; `giverPoints += (d1 ≤ 1) + (d2 ≤ 1)`; exact hits collected for the animation; a summary line per guesser
   ("Alice: D7, then D6 - +5").
8. **Reveal** — cue-giver `updateScore` (+giverPoints); target deck relabelled "★ <names on it>", inspectors → everyone,
   highlighted gold; 10-s card to everyone with the swatch image, header "The colour was D7!", the summary lines and
   the cue-giver's points; `animateBox` winner on exact hitters (skipped when none); 25-s host "click it to continue"
   SCWD on the target deck (pulse).
9. **Cleanup** (all 96 labels cleared with one `setDeckLabels`, `removeAllHighlightDecks`, `removeWidget`,
   `currentMinScore`, `deckLabels` reset) → **Play again?** (Emeralds host vote, every round) → **Reset scores**
   (`skip: !reset`) → **End round** (`restoreWidget`, `checkWinCondition`) → **Change players** (both flags, empty).

Scoring per the spec: guess at distance 0/1/2 → 3/2/1; cue-giver +1 per guess within distance 1 (both guesses count,
so a cue-giver can bank up to 2 × numGuessers). Highest total wins; ties share.

## Deviations / things I could not verify without a call

1. **Widget hidden while the cue-giver types.** The validator warns on `createInput` with the widget visible, so
   both cue inputs are wrapped in `removeWidget`/`restoreWidget` (0/0). Cost: guessers see an empty stage for up to
   30 s per cue, and the cue-giver loses the board — mitigated by putting the target swatch image in the input
   (`createInput.image`, used by the trivia setups) and its coordinate in the question. If Ankit prefers the board
   to stay up while cues are typed, delete the two wrap actions in `cue_group` (accept 2 warnings).
2. **`createInput.image` passed as a cached alias** (`cached.image: "targetDeck"`, a deck name that is also an
   image alias). Alias-via-cached is proven for `createNotification` (`bannerImg`), and the payload merge is
   universal; not proven for `createInput` specifically. Fallback: `computed.image` = the swatch URL (the URLs are
   in `palette_images.json`).
3. **Smart-parallel `selectCentralWidgetDeck` per guesser** (Dodgeball's "Pick move" shape, unverified in wave 1).
   Per-iteration `lastActionResult` is read inside the block and written into `guess<n>[guesser]`; actors/durations
   come from precomputed index-keyed dicts (no `selectElement(guessers, spaIndex)` scratch var). Check: with 3+
   guessers, every guesser gets their own prompt and everyone's pick is labelled after the phase.
4. **Timeouts count as a random guess.** `defaultSelect` is a random swatch and the result cannot distinguish a
   click from the default, so an AFK guesser occasionally scores. Alternative: `defaultSelect` = a fixed corner
   (A1) — one line in `guess_group`.
5. **Deck labels on empty (`emptyImage`) decks** carry the whole reveal: "★ YOUR COLOUR" for the cue-giver
   (inspectors = cue-giver only), player names on picked swatches, "★ <names>" on the target. Party Crasher labels a
   deck holding a card and its END button (an emptyImage deck) has a label, so this should render; check the labels
   are legible at 12 columns. If they wrap badly, the white/gold `highlightDecks` rings still show the picks and the
   reveal card lists every guess coordinate.
6. **`checkIfSingle` on the one-word cue** (used by One Word / Squarefall / Phantom Ink): a multi-word cue should be
   refused and the cue-giver retypes; on timeout the cue is "(no cue)". The two-word cue is not enforced. Colour
   words are not restricted (the input's `options.restrictedWords` is ROLF-specific per the docs) — rules are
   stated in the question, the secret card and the tutorial instead.
7. **Same guesser on the same swatch twice** shows their name twice on that deck ("Alice, Alice") — the label dict
   appends per guess. Cosmetic.
8. **`highlightDecks` called several times with different colours** (white per pick, then gold on the target). If
   the engine keeps only the last highlight set, the target still ends up gold (it is applied last).
9. **Layout**: `changeLayout HIGHLIGHT/VERTICAL` percent 55 (Dodgeball uses 55 for 10 rows); widget ratio "1"
   (square swatches, Intransitive uses "1" for a 9×9). 8 rows × 12 columns will be ~60-px tiles on a laptop; the
   corner labels are 21 % of the tile so they should stay readable.
10. Round card + secret card are two notifications at round start (5 s + 8 s). The round card is the only way
    guessers learn who is giving cues (the SCWD question repeats the name); drop it in `round_setup` if it feels slow.
11. The pre-created staging copy carried Party Crasher's storefront copy; the describe PATCH replaced
    name/banner/description/rules/tags/url. `testData` left as is.
12. Roster open; spectators see every notification (engine behaviour), including the cue-giver's private secret
    card — same as wave 1.

## Standard kit / hoisting

- Tutorial: hoisted enigma mixVote (`tutorialTitle`, `everybodyNobodyTargets/Options`, `whoNeedsTutorial`), no
  colour overrides; 5 learner notifications + `tutorial:false`. Welcome uses the host `formatString`, duration 8.
- Play-again: Emeralds vote with `playAgainTitle` / `wouldYouLikeTo` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; `playAgain`/`reset` saveValueInCache literals kept (parity). Widget removed in
  Cleanup before the vote and restored in End round.
- PostGame: Emeralds winner notification with `winnerHeaderFmt` + `winsWord`/`shareWinWord`; `endClip`.
  `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`.
- 46 strings keys (no orphans, none written at runtime — the generator asserts it) incl.
  `bannerImg`/`wallpaperImg`/`boardBgImg`, `swatchLabels` (the 96 coordinates), every notification/input/SCWD/vote
  copy, the label formats. `visualSettings` = charcoal `#26262E` / white / gold `#F6C44A`; zero per-action colours.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`,
  `setRole player`, score ← `currentMinScore` cached at Cleanup, `showScore`, `changeLayout`);
  `turnPlayerToSpectatorActions` (players/numPlayers, `changeLayout`); flags on the trailing empty "Change players"
  group. Cue-giver/guesser lists are rebuilt every Round setup, so nothing else is needed.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), round card, secret card (cue-giver), reveal, winner.
- feedback_animatebox_empty_list → ✓ `exactHitters` animateBox is skipped when the list is empty.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards / hands.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "all" team.
- feedback_game_naming → ✓ rethemed to Palette; own board (8×12, not 30×16), own copy, own art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip in Setup board, endClip in postGame.
- feedback_card_game_required_setup → ✓ all 96 widget decks `public: true`, `changeLayout VERTICAL`; no hands so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate: neutral charcoal `board_bg` instead of wood so the colours read true.
- feedback_getcardfield_vs_getobjectfield → ✓ neither used (no cards; guesses are deck names).
- feedback_cache_repeated_subexpressions → ✓ per-guesser data precomputed into dicts; the validator's 3× check is clean.
- feedback_parallel_precompute_pattern → ✓ `guesserLists`/`guesserDurations` built in a repeat before each parallel block; the pick is inlined into `setCachedObjectFieldValue` (no shared scratch).
- feedback_parallel_block_patterns → ✓ no group-level skipCondition on the parallel groups; no dependent blocks.
- feedback_select_central_widget_deck_result → ✓ `getCachedObjectValue(lastActionResult, guesser, default)`; `getObjectKeys`/`Values` not needed.
- feedback_voteresult_shape → ✓ only the play-again vote reads a voteResult (`isTargetGotMajority`).
- feedback_widget_hide_around_votes → ✓ both `createInput`s and the play-again vote run with the widget removed.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards/one-off deals.
- feedback_no_parallel_for_action_loops → N-A no `[]` loops.
- describe: five keys, "Palette Overview", `3-10` both fields, `4 mins/round` = `timePerRound 4`, fixed section names, `icon.png`, no `<b>`, tags from the live set → ✓.
- staging upload → ✓ open API PATCH, round-trip verified byte-for-byte. No memory note written (deliverables are the files above).

## How to play-test it (Ankit)

1. ptr → New call → "Palette" → 3+ players (bots fine) → Start. Expect the charcoal/gold welcome with the swatch-grid
   banner, then the host's Everybody!/Nobody! tutorial mixVote; run it once and check the 5 cards read well.
2. Round 1: the widget should show the 8×12 colour board with corner labels A1…H12 legible; the round card names
   the cue-giver (player 1), and only the cue-giver gets the secret card and sees "★ YOUR COLOUR" under one swatch.
3. Cue 1: the board disappears and only the cue-giver gets the input with the swatch image; typing two words must be
   refused (`checkIfSingle`); after submitting, the board returns and every guesser gets "X's one-word cue: …" with
   the whole board clickable (30 s). Let one guesser time out to confirm a random swatch is picked.
4. After the first guesses: each picked swatch shows the picker's name(s) and a white ring, visible to everyone; the
   cue-giver then gets the two-word input quoting cue 1, and the second guessing phase follows.
5. Reveal: the target turns gold with "★ <names>", the 10-s card lists every guesser's two coordinates and points
   (3/2/1 by distance, diagonals included), the cue-giver's +1-per-near-guess, exact hitters get the winner animation,
   scores update on the cameras; host clicks the gold swatch to continue.
6. Host "Keep scores" → round 2 must rotate the cue-giver, clear all labels/rings and pick a different target;
   "Reset scores" zeroes; "I'M SO DONE" ends with the winner/share-the-win banner. Between rounds, have a spectator
   join: they should arrive on the lowest score and be a guesser (or, in their turn, cue-giver) next round.
