# Same Prompt — build status (2026-09-20)

Retheme of Gartic Phone's **Icebreaker** mode. 3–16 players, 4 mins/round, tags
`drawing game, icebreaker, creativity`. One prompt per round for everyone ("Draw your go-to
comfort food"); every player draws their own answer on a private whiteboard (75 s). With 8 or
fewer players the drawings are shown anonymously one at a time and everyone guesses the artist
(+1 per correct guess, +1 to the artist per person who spotted them); with more than 8 the
drawings are shown with names and everyone votes a favourite (+2). Emeralds play-again each round.

## Where it is

| | |
|---|---|
| Staging setup | `9477076e-86b7-4228-88e4-b14fa370f14f` on https://ptr.ludio.gg — name now **Same Prompt** (was "Same Prompt (WIP)", a Stitch Up copy) |
| Deck | none — no cards, no widget (votes are player-target votes with the drawing as the vote image) |
| Bundle | `../setups/ludio-v1-engine-setup/dist/app.output.js` (no createCard/createCustomDeck/widget/dealDeck) |
| Game JSON | `game_jsons/same_prompt.json` — **0 errors / 0 warnings** (template stitch_up.json: 0 / 0) |
| Describe JSON | `game_jsons/same_prompt_describe.json` — 0 / 0 |
| Generators | `scripts/same_prompt/gen_same_prompt_images.py` (Pillow art + Cloudinary upload, `/usr/bin/python3`), `gen_same_prompt.py` (bank + kit → game JSON + describe JSON), `push_same_prompt.py` (PATCH raw → PATCH describe → re-GET → diff; snapshots in `scripts/same_prompt/staging_snapshots/`) |
| Content bank | `new_games_2026/content/same_prompt.json` — 150 prompts, all loaded as `strings.Default.promptBank` (never written; `unusedPrompts` is the consumed copy, refilled from the bank when empty). One prompt is rewritten at load time (see deviation 1) |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/same_prompt/`, generated with Pillow, flat colour, no third-party art):
- banner 1080² — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/same_prompt/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/same_prompt/wallpaper.jpg
- blank 600×750 ("No drawing submitted" placeholder for a missing capture) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/same_prompt/blank.png

## How the artist-matching vote is structured

There is no matching UI in the engine, so "match the artist" is **one `createVote` per drawing,
sequential, in a shuffled order** (`revealOrder = shuffleList(players)`), inside a
`repeat numPlayers` group ("Guess the artist"):

- `type: target_point`, `targets: players` (ALL players, including the artist — leaving them out
  of the target list would give the answer away), `actors: players minus the artist` (the artist
  just watches; the vote's image is visible to non-actors, as Frantic/Contour rely on), `image`
  = that drawing's capture URL, question "Whose answer is this? Click on the player you think drew
  it.", 20 s, `oneClick`, revoting allowed, `get_all_votes` (closes early when everyone has clicked),
  results hidden (`showResultInRealTime: false`, 1-s result flash).
- Result read from `lastActionResult.answersVoters[artistId]` (the `{targetId: [voterIds]}` dict
  that `target_point` votes produce — Hungarian Mafia reads it the same way), minus the artist
  defensively. `numCorrect = listLength(that)`.
- Scoring in one `updateScore` (skipped when nobody was right): correct guessers `+1` each, the
  artist `+numCorrect` (two entries, disjoint lists — nobody appears twice).
- Then the reveal: the artist's box is highlighted, correct guessers get the winner Lottie, and a
  6-s "X's answer" card shows the drawing with "Spotted by A, B - 1 point each, and 2 points to
  the artist!" (or "Nobody guessed it"). `removeAllHighlights`, next drawing.
- The round's most recognisable answer (max `numCorrect`, boolean-flag update pattern) becomes a
  `createMoment` (list1 = the artist, list2 = the players who spotted them, mediaUrl = the drawing).

So the "match" and the "gallery reveal" are merged: guess → reveal → guess → reveal. There is no
separate reveal pass in match mode (it would double the round length for no information).

**Favourite mode (> 8 players)** skips all of that: a `repeat` gallery of 6-s "X's answer" cards
(shuffled order, drawing + the prompt), then one `target_point` `createVote` "Whose drawing was
your favourite?" (30 s, actors = targets = players), tally per player from `answersVoters` minus
self-votes, every player with the max count (> 0) gets `+2`, the winner Lottie, an 8-s card with
their drawing, and a `createMoment` (list1 = the artist, list2 = their voters). "No votes!" card if
the max is 0. Mode is `matchMode = numPlayers <= 8`, evaluated at round setup, so a roster change
between rounds can flip it.

## What a round does

1. **Round setup** — `roundNumber`, `reset=false`, `matchMode`, pop one prompt from the shuffled
   `unusedPrompts` (refill from `promptBank` when empty), `drawQuestion` = "<prompt> - draw YOUR
   answer, then hit Submit.", `drawingUrls = {}`, `revealOrder`, per-round lists reset,
   `startClip`, 6-s "Round N" card with the prompt.
2. **Prepare drawing** (sequential `repeat`): spaIndex-aligned `drawActors` (single-id lists) and
   `drawDurations` (75 s, or 1 s if that player is disconnected).
3. **Draw** (`parallel smart qnt numPlayers`): `createDrawing` private, portrait (`vertical: true`),
   `capture`, `get_all`, 6 tools + 11 shared colours; its saveValueInCache writes
   `drawingUrls[playerId] = lastActionResult.url` (blank placeholder if missing) in one inlined
   `setCachedObjectFieldValue`. Then a green "done" highlight and a 5-s private "Got it!" card
   showing the capture.
4. **Finish drawing** — `removeAllHighlights`, clear the lists.
5. Match mode or favourite mode as above (group-level `skipCondition`s on `matchMode`).
6. **Round end** caches `currentMinScore` → **End game?** (Emeralds host vote, `checkWinCondition`)
   → **Reset scores** → **End clip** → **Change players** (both spectator flags, empty).

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format
  hoisted, colours dropped; 5 learner cards (concept, guessing, guess scoring, big groups, rounds)
  + `tutorial:false`.
- Play-again: Emeralds vote with hoisted title/question/targets/options; `playAgain`/`reset` svc
  left literal (validator parity). PostGame: Emeralds winner notification (`fmtWinnerLine`,
  `winsWord`, `shareWinWord`) + `endClip`. `winnersInfo.userIds = getPlayersWithMaxScore`,
  `showScore` in `beforeLoopActions`.
- 48 strings keys, every player-facing string included (plus `bannerImg`/`wallpaperImg`,
  `drawColors`, `blankDrawingUrl`, `promptBank`). `visualSettings` = periwinkle `#EEF3FF` / navy
  `#1E2A44` / indigo `#5E60CE`; zero per-action colours.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers
  via `allPlayers`, `setRole player`, score ← `currentMinScore`, `showScore`, `changeLayout`),
  `turnPlayerToSpectatorActions` (lists + layout), flags on the trailing empty group. Transitions
  only fire between rounds, so `revealOrder`/`matchMode` always see a stable roster.
- Layout: `HIGHLIGHT / VERTICAL / 50` on the first loop (as Stitch Up / Frantic), no widget.

## Deviations / judgement calls / unverified engine assumptions

1. **One bank prompt rewritten at load time.** "Draw what you'd grab first if the house caught fire
   (not people or pets)" → "… caught fire - not people or pets": parentheses collide with
   `formatString`'s `($n)` placeholders (the prompt is an argument in four formats). The bank file
   is untouched; `gen_same_prompt.py` prints the rewrite. Edit the bank if you prefer other wording.
2. **`image` on a `target_point` createVote** (inherited assumption, widened): Frantic (prod) and
   Contour show a drawing via `cached.image` on a `target_poll` vote and non-actors see it. I assume
   the same field works on a `target_point` (click-a-player) vote and that the artist, who is not an
   actor, still sees the drawing. If the artist sees nothing, the fallback is to make everyone an
   actor and keep the existing `listsSubtract(…, artist)` guard (self-votes then cost nothing).
3. **`answersVoters` for `target_point` is `{targetId: [voterIds]}`** — Hungarian Mafia reads it
   that way on prod; not re-verified here.
4. **The vote's 1-s result flash** (`showResultDuration: 1`) will briefly mark the most-voted player,
   which may not be the artist. Set it to 0 if that reads as a spoiler; the real reveal is the card
   right after.
5. **Disconnected / non-drawing players** get a 1-s canvas and the "No drawing submitted"
   placeholder; in match mode that drawing still comes up for guessing (a free point for whoever
   guesses the missing player). Whether a 1-s timeout produces a capture at all is unverified
   (inherited from Stitch Up).
6. **Round length at 8 players** is ~75 s draw + up to 8 × (20 s vote + 6 s reveal) ≈ 4.7 min if
   every vote runs to the timer; `get_all_votes` closes votes as soon as everyone has clicked, so
   real rounds should land near the advertised 4 minutes. Trim `GUESS_SECONDS` in the generator if
   not.
7. **No favourite vote in match mode** (spec: matching for ≤ 8, favourite for > 8). The match-mode
   `createMoment` is for the most recognisable answer instead of a favourite.
8. **Ties in favourite mode** all pay +2 (one `updateScore` per winner via per-action skips).
9. **`bestArtist` starts as `""`** each round; the "Match moment" group is skipped whenever
   `bestCount == 0`, so the empty id is never used.
10. Inherited from Stitch Up and still unverified: parallel-branch `setCachedObjectFieldValue`
    writes to one shared dict (Frantic `drawingMap` pattern, keyed here by player id); the
    Emeralds-style `currentMinScore` grant on join.
11. The pre-created staging copy carried Stitch Up's name "(WIP)", banner and `filler` tag — all
    replaced by the describe PATCH. Its `testData` (4 test players with red/blue codemaster roles,
    from Sketchophone) was left untouched; it does not affect play.
12. No memory note written (the brief's deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), 1 round-start, 1 private "got it" per drawing, one reveal card per drawing (the payoff), winner/no-votes card, post-game.
- feedback_animatebox_empty_list → ✓ the match-mode animateBox is skipped unless `gAny` (list non-empty); the favourite one unless `aWin` (single id).
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed; own prompts, own art, own copy.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` in the welcome, `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip per round, endClip at round end and post-game.
- feedback_staging_upload_method → ✓ open API PATCH, round-trip verified.
- feedback_describe_required_fields / no_bold → ✓ five keys, "Same Prompt Overview", `3-16` both fields, `4 mins/round` = `timePerRound`, no `<b>`, `icon.png`, fixed section names.
- feedback_end_of_round_three_option_vote → ✓ Emeralds verbatim (hoisted labels).
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards/one-off deals.
- feedback_parallel_block_patterns / feedback_parallel_precompute_pattern → ✓ per-player inputs precomputed into spaIndex-aligned lists; the only parallel write is one inlined `setCachedObjectFieldValue` with a distinct key (player id) per branch; no stage-level skip on the parallel group.
- feedback_voteresult_shape → ✓ results read via `answersVoters` dict, never `voteResult.0`.
- feedback_cache_repeated_subexpressions → ✓ validator-clean (0 warnings).
- feedback_no_html_in_question → ✓ `<b>` only in createNotification text.

## How to play-test it (Ankit)

1. ptr → New call → "Same Prompt" → 3+ players → Start. Expect the periwinkle/indigo welcome with the banner, then the host's tutorial mixVote; the 5 cards should read well and not replay next round.
2. Round 1: a 6-s "Round 1" card with the prompt, then everyone gets a private portrait whiteboard whose question is "<prompt> - draw YOUR answer, then hit Submit." Draw something and Submit: your box goes green and you get "Got it!" with your capture.
3. **Match mode (≤ 8):** a vote pops with one drawing and "Whose answer is this?" — click a player. **Check the artist (who cannot vote) still sees the drawing** (deviation 2). When it closes: the artist's box is highlighted, correct guessers get the Lottie, and the "X's answer" card names who spotted it; scores move +1 per correct guess and +count to the artist.
4. After the last drawing the round should end straight into the host's Keep/Reset/Done vote (a moment is filed silently for the most recognisable answer).
5. **Favourite mode (9+):** instead, N 6-s "X's answer" cards, then one "Whose drawing was your favourite?" vote (30 s); the winner(s) get +2, the Lottie and the 8-s card with their drawing. Vote for yourself and confirm it is not counted.
6. Host "Keep scores" → round 2 gets a fresh prompt; "Reset scores" zeroes; "I'M SO DONE" ends with the winner/share-the-win banner. Have a spectator join between rounds and confirm they arrive on the lowest score and draw in the next round.

## Renamed to **Who Drew?** + simplified (2026-09-27, Ankit review) — pushed to staging, read-back MATCH

- Name "Who Drew?" (setup name, describe, welcome, tutorial, clip title, banner art re-rendered and re-uploaded to the same `images/zee_games/same_prompt/banner.png`; served bytes hash-verified). File and script names keep `same_prompt`.
- **maxPlayers 16 -> 8; favourite-vote mode removed** (Ankit: drawing quality varies too much across devices/connections for a favourite vote, and a different game at 9+ is confusing). Match-the-artist is the only mode; `matchMode` gone. Supersedes step 5 above.
- Tutorial is now 4 cards (big-groups card dropped). Rulebook: one prompt / Who drew it? / Scoring / Rounds.
- Play-again host vote only every 3 rounds (`roundsSinceVote`, reset after the vote). `reset` is already cleared at every round setup.

## 2026-09-27 (second pass) — on staging, read-back MATCH
- Reveal header "This is <name>'s drawing!". The guess vote has `showResultInRealTime: true` (still private).
- End-of-round gallery: every drawing on the central widget (gallery_0..7, labelled with the artist, portrait
  0.8 cards, light wallpaper background, black labels). The host clicks any drawing to continue (30 s).
  The describe url is now `dist_cards`.

## 2026-10-05 — PROD: renamed **Who Drew That?** + missing `place` sound (Ankit: "directly on production")
- Prod `61f46133` PATCHed (raw + name + description), read-back match; backup `scripts/same_prompt/prod_backup_20261005_pre_who_drew_that.json`.
  Patched prod's OWN raw (it carries an inline animateBox delay the generator doesn't emit), changing only: soundboard
  `place` (the gallery cards' sound was never defined -> "place not found in the soundboard"; now jack_in_the_box/draw.mp3)
  and the 4 name strings. Banner re-rendered "WHO DREW THAT?" (same URL, so staging shows it too; bytes hash-verified).
- Generator + describe updated (GAME_NAME). Staging `9477076e` NOT pushed - still says "Who Drew?".
