# Main Event — build status (2026-09-20)

Retheme of Jackbox's **Champ'd Up**. 3–8 players, 8 mins/round, tags `drawing game, creativity,
filler`. Everyone draws the champion of a ridiculous title ("The Champion of Parallel Parking"); each
champion is passed to another player who sees the drawing but NOT the title and draws a challenger; the
face-offs go one at a time on a versus board and everyone who didn't draw the two fighters votes.

## Where it is

| | |
|---|---|
| Staging setup | `dfd27250-3d01-4177-bebe-f9cbc3ef1631` on https://ptr.ludio.gg — name now **Main Event** (was "Main Event (WIP)", a Merch copy) |
| Deck | none — no cards, no widget (fighters are Cloudinary composites shown in notifications and in the vote `image`) |
| Bundle | `../setups/ludio-v1-engine-setup/dist/app.output.js` (no createCard/createCustomDeck/widget/dealDeck; same as Merch / Stitch Up) |
| Game JSON | `game_jsons/main_event.json` — **0 errors / 0 warnings** (template merch.json: 0 / 0) |
| Describe JSON | `game_jsons/main_event_describe.json` — 0 / 0 |
| Generators | `scripts/main_event/gen_main_event_images.py` (Pillow art + Cloudinary upload, `/usr/bin/python3`), `gen_main_event.py` (bank + kit → game JSON + describe JSON), `push_main_event.py` (PATCH raw → PATCH describe → re-GET → diff; snapshots in `scripts/main_event/staging_snapshots/`) |
| Content bank | `new_games_2026/content/main_event.json` — 150 titles, all loaded into `strings.Default.titleBank` (+ `titleBankEnc`, the same titles percent-encoded for Cloudinary text layers, and `titleIndexes` 0..149). Titles are drawn without repeats until the bank runs short of `numPlayers`, then it reshuffles; the game never depends on the bank's size |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/main_event/`, generated with Pillow, flat colour, no third-party art):
- banner 1080² — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/main_event/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/main_event/wallpaper.jpg
- champ_canvas 800×480 (the champion artist's whiteboard background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/main_event/champ_canvas.png
- chal_canvas 800×480 (the challenger artist's whiteboard background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/main_event/chal_canvas.png
- versus 1600×960 (the face-off board) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/main_event/versus.png
- blank 800×480 "(no fighter)" fallback — https://res.cloudinary.com/liars-club/image/upload/v1789889115/drawings/main_event_blank.png — **deliberately in the engine's `drawings/` folder** and referenced by its versioned URL, so it has the same URL shape as a real capture and the same substring offsets apply (Stitch Up / Merch pattern).

## The split canvas — how "sees the drawing, not the title" works

The whiteboard is landscape (5:3). Both artists get a `defaultImage` that splits it down the middle:

- **Champion canvas** = `champ_canvas.png` + the title as a Cloudinary text layer centred in the LEFT
  panel (`fmtChampCanvasUrl`, `($1)` = the pre-encoded title). The artist draws in the white RIGHT half.
- **Challenger canvas** = `chal_canvas.png` + the champion's fighter (see below) padded into the LEFT
  panel's slot (`fmtChalCanvasUrl`, `($1)` = the champion capture's public id). The artist draws on the RIGHT.
- **A fighter** = the RIGHT HALF of a capture: `l_drawings:<id>/c_crop,w_0.5,h_1.0,g_east/c_pad,w_W,h_H,b_white`.
  Captures include the defaultImage (Stitch Up / Contour), so this crop is also what strips the title
  panel off the champion's capture before the challenger sees it. The panel edge stops at 47 % of the
  canvas to leave a margin for the 50 % crop.
- **Versus board** = `versus.png` + champion fighter (left slot) + challenger fighter (right slot) + the
  title as a white text layer in the red band (`fmtPairUrl`, `($1)`/`($2)` = public ids, `($3)` = encoded title).

Facts established against the live cloud (every template fetched and opened with Pillow, 200):
- **`c_crop,w_0.5` with no `h` halves BOTH dimensions** (a 540×324 capture became 270×162). `h_1.0`
  is load-bearing and is in every template.
- Fractional crop → `c_pad,b_white` → `fl_layer_apply,g_north_west,x_,y_` chains fine inside a layer.
- `l_text:Arial_64_bold_center:<encoded>,co_rgb:FFFFFF,w_1400,c_fit` wraps a long title to two lines
  (Merch's finding: `w_,c_fit` must be in the same component as `l_text`).
- Sample board built with exactly the game's template from a real capture + the blank fallback:
  https://res.cloudinary.com/liars-club/image/upload/l_drawings:drawings_Tue%20Jun%2030%202026_a575e3da-a5a4-43ff-9f3e-e9fdeaa904e0_1782801254434/c_crop,w_0.5,h_1.0,g_east/c_pad,w_560,h_610,b_white/fl_layer_apply,g_north_west,x_120,y_300/l_drawings:main_event_blank/c_crop,w_0.5,h_1.0,g_east/c_pad,w_560,h_610,b_white/fl_layer_apply,g_north_west,x_920,y_300/l_text:Arial_64_bold_center:Parallel%20Parking,co_rgb:FFFFFF,w_1400,c_fit/fl_layer_apply,g_north,y_70/images/zee_games/main_event/versus.png

Titles are percent-encoded at BUILD time (`titleBankEnc`, gen script refuses any character it can't
encode), so there is no per-character encoder loop like Merch's. Capture-URL surgery is Stitch Up's:
prefix offset 51 (50 for `http://`) found by checking the first 5 chars, public id =
`substring(off + 21, len − 4)`.

## What a round does

1. **Round setup** — `roundNumber`, `reset=false`, `titlePool = shuffle(unusedTitles, or the whole bank
   if fewer than N are left)`, `roundTitleIdx = first N`, `unusedTitles = the rest`; capture dicts and
   per-round lists cleared; `blowIdx/blowMargin = -1`; `startClip`; 6-s "Round N" card.
2. **Champions** (Prepare → Draw → Finish): *Prepare* (sequential `repeat`) builds spaIndex-aligned
   `drawMatchups` (matchup = player index), `drawQuestions` ("THE CHAMPION OF <title> - draw this title's
   champion in the white zone on the RIGHT. 60 seconds!"), `drawDefaults` (the champion canvas URL) and
   `drawDurations` (60 s, or 1 s if disconnected). *Draw* (`parallel smart`): `createDrawing` private,
   landscape, capture, all tools + 11 colours, `defaultImage` from the list; its saveValueInCache writes
   `champUrls[matchup] = lastActionResult.url` (blank fallback) as one inlined `setCachedObjectFieldValue`.
   Green highlight + 4-s private "Champion saved!" card with the raw capture.
3. **Pass it on** — 5-s card to everyone.
4. **Challengers** — same shape; player p draws the challenger of matchup `(p + N − 1) mod N` (whose
   champion `players[p−1]` drew). Its canvas URL layers that champion's fighter into the left panel.
   `chalUrls[matchup] = url`. "Challenger saved!" card.
5. **Build matchups** (`repeat N`) — `mTitle`, `mChampArtist = players[i]`, `mChalArtist =
   players[(i+1) mod N]`, `mPair` (the versus board URL).
6. **Face-off intro** (4 s) → **Face-off** (`repeat N`): a 4-s reveal card ("THE CHAMPION OF <title>!
   CHAMPION on the left, CHALLENGER on the right …", board image, reveal sound) → `createVote`
   (`target_poll`, targets CHAMPION / CHALLENGER, `image` = the board, actors = `players − {the two
   artists}`, 20 s, `oneClick`, results hidden until close, 3-s result) → resolve from `answersVoters`:
   ties go to the challenger; `foPoints = votes received (+2 if the challenger wins)`; the blowout
   tracker uses the boolean-flag pattern (`foIsBlow` decided once, then `blowIdx`/`blowMargin` updated
   from it) → `updateScore` (skipped when nobody voted) → 6-s result card naming both artists, the winner,
   the count and the points (or "Nobody voted - the title stays vacant") → success sound + winner Lottie.
7. **Blowout** (skipped if no matchup got a vote) — 6-s card with that board and `createMoment`
   (list1 = winning artist, list2 = losing artist, mediaUrl = the board).
8. **Round end** caches `currentMinScore` → **End game?** (Emeralds host vote, `checkWinCondition`) →
   **Reset scores** → **End clip** → **Change players** (both spectator flags, empty).

Time at 8 players ≈ 2 × 65 s drawing + 8 × (4 + 20 + 3 + 6) s face-offs + cards ≈ 7 min.

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format
  hoisted (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours
  dropped; 5 learner cards + `tutorial:false`.
- Play-again: Emeralds vote with hoisted title/question/targets/options; `playAgain`/`reset` svc left
  literal (validator parity). PostGame: Emeralds winner notification (`fmtWinnerLine`, `winsWord`,
  `shareWinWord`) + `endClip`. `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` in
  `beforeLoopActions`.
- 59 strings keys, every player-facing string included (plus `bannerImg`/`wallpaperImg`, `drawColors`,
  the three URL templates, `blankCaptureUrl`, `champChalTargets/Options`, `titleBank`, `titleBankEnc`,
  `titleIndexes`); no orphan keys. `visualSettings` = cream `#FFF7E6` / navy `#1E2140` / red `#D9432F`;
  zero per-action colours.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via
  `allPlayers`, `setRole player`, score ← `currentMinScore`, `showScore`, `changeLayout`),
  `turnPlayerToSpectatorActions` (lists + layout), flags on the trailing empty group. Transitions only
  fire between rounds, so every per-round list is rebuilt for the new N.
- Layout: `HIGHLIGHT / VERTICAL / 50` on the first loop, no widget.

## Deviations / judgement calls / things I could not verify without a call

1. **The split canvas is the load-bearing assumption.** It relies on (a) `createDrawing.defaultImage`
   being painted to fill the 5:3 canvas exactly (Stitch Up's strip and Contour's cumulative drawing make
   the same assumption — inherited, unverified) and (b) the capture including the defaultImage (Stitch Up
   verified this on real captures). If (a) is wrong (letterboxed), the 50 % crop still shows the right
   half of the canvas — the drawing zone — with a sliver of the divider at worst; the title text ends at
   43 % so it cannot leak. If (b) is wrong, the fighter crops are transparent-backed and get padded
   white — identical result. **If the whiteboard does not render the defaultImage at all**, the champion
   still has the title in the question text, but the challenger would have nothing to react to: fall
   back by adding a private notification with the champion image before the challenger's
   `createDrawing` (one `notif` in `drawing_groups("chal")`).
2. **Scoring interpretation.** The brief says "the winner's artist gets +1 per vote share, and an
   underdog bonus +2 if the challenger wins". Built as: the winning fighter's artist scores **1 point per
   vote received** (= vote share × voters), the loser scores 0, ties go to the challenger (the original's
   underdog-wins-ties rule) and a challenger win adds +2. Champ'd Up pays BOTH sides by share; if that is
   preferred, add a second `updateScore` for `foLoserArtist` with `foLoseN` (a 3-line change in
   `faceoff_groups`). Voter counts vary with N (N − 2 voters per matchup), so points are only comparable
   within a game — no `highScore` in `winnersInfo`.
3. **Artists don't vote on their own matchup** (per the brief: "everyone else votes"). At 3 players that
   is a single voter deciding each bout. The two artists are not actors of the vote; they see the 4-s
   reveal card and the 6-s result card, and whatever the engine shows non-actors during a vote (unknown).
4. **Authorship is hidden until the result** (the reveal card and the vote name no artists; the result
   card names both) — Champ'd Up's rule; the brief did not say.
5. **No round-2 "surprise contest" / tag-in roster** (the original's second-round twist) and no
   audience — one create-and-fight structure per round; the play-again vote provides rounds.
6. **URL-shape assumption** (as Stitch Up / Merch): `lastActionResult.url` =
   `http(s)://res.cloudinary.com/liars-club/image/upload/v<10 digits>/drawings/<id>.png`. Spaces in
   ids stay `%20`. Anything else 404s the composites.
7. **Disconnected / non-drawing players.** A branch whose actor is disconnected runs for 1 s; if the
   engine then produces no `url`, that fighter is the grey "(no fighter)" doodle (the game continues).
   Whether a capture happens at all on a 1-s timeout is unverified (inherited).
8. **Numeric dict keys.** `champUrls`/`chalUrls` are keyed by the matchup index (a number) via
   `setCachedObjectFieldValue` / `getCachedObjectValue` — the Stitch Up assumption, inherited.
9. **`createVote` with `image` + `cached.actors` = a computed player subset** — the vote shape is
   Merch's bracket vote (image in a group vote) with `actors` narrowed; `showResultDuration: 3` shows the
   tally to the voters before our result card.
10. **Cloudinary first-render latency** ~1–2 s per new composite (nothing is pre-warmed): the challenger
    canvas, the reveal card or the vote may open before its image lands. Pair URL ≈ 500 chars.
11. **Landscape whiteboard** (`vertical: false`) — required by the split. Merch and Stitch Up ship the
    same and the `drawings/` folder holds 5:3 landscape captures, but I have not seen the landscape UI.
12. **Text-layer encoding** for titles happens at build time; the gen script refuses a title with a
    character outside letters/digits/space/`. ! * - _ ' , / ? & …`. All 150 current titles pass.
13. The pre-created staging copy carried Merch's name "(WIP)", banner and copy — replaced by the describe
    PATCH; its `testData` (4 test players with red/blue codemaster roles) was left untouched.
14. No memory note written (the brief's deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), round-start, "pass it on",
  face-off intro, private "saved" confirmations (Merch / Stitch Up precedent), per-matchup reveal +
  result (the payoff), blowout; wins are also sound + Lottie.
- feedback_animatebox_empty_list → ✓ `foWinnerList` is always one id and the action is skipped when
  nobody voted.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed; own titles (bank), own art, own copy.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` in the welcome, `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip per round, endClip at round end and post-game.
- feedback_staging_upload_method → ✓ open API PATCH, round-trip verified.
- feedback_describe_required_fields / no_bold → ✓ five keys, "Main Event Overview", `3-8` both fields,
  `8 mins/round` = `timePerRound`, no `<b>`, `icon.png`, fixed section names, `dist` url.
- feedback_end_of_round_three_option_vote → ✓ Emeralds verbatim (hoisted labels).
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards/one-off deals.
- feedback_parallel_block_patterns / feedback_parallel_precompute_pattern → ✓ per-player inputs
  precomputed into spaIndex-aligned lists (`drawMatchups`, `drawQuestions`, `drawDefaults`,
  `drawDurations`); the only parallel writes are inlined `setCachedObjectFieldValue`s keyed by matchup;
  no stage-level skip on the parallel groups.
- feedback_voteresult_shape → ✓ the face-off reads `answersVoters`; `voteResult.0` never used.
- feedback_posthandlers_and_duration → ✓ no postHandlers (group vote; a no-vote bout is handled
  explicitly); single-actor drawing durations use the `allConnectedUsers` ifElse.
- feedback_cache_repeated_subexpressions → ✓ validator-clean (0 warnings).
- isAnnounceOnly → ✓ not used anywhere.

## How to play-test it (Ankit)

1. ptr → New call → "Main Event" → 3+ players → Start. Expect the cream/red welcome with the belt
   banner, the host's tutorial mixVote, 5 readable cards that do not replay next round.
2. Round 1, champion canvas: a landscape whiteboard whose LEFT panel shows "THE CHAMPION OF" + your
   title in the cream panel and whose RIGHT half is white — **this is the key check**: if the panel is
   missing or letterboxed, note it (deviation 1). Draw a fighter on the right, Submit → green box +
   "Champion saved!" showing your capture.
3. After "Pass it on", the challenger canvas: the LEFT panel must show **someone else's champion, cropped
   to their right half with no title text visible**, in the white slot under "BEAT THIS!". Draw on the
   right, Submit → "Challenger saved!".
4. Face-offs: per matchup a 4-s reveal card with the versus board (title in the red band, CHAMPION left,
   CHALLENGER right, both fighters white-backed), then a CHAMPION / CHALLENGER vote for everyone **except
   the two artists** (check the artists get no vote), then a 6-s result card naming both artists, the
   winner, "X votes to Y" and "+P" — with " UNDERDOG BONUS +2!" when the challenger wins or ties.
5. Let nobody vote on one bout → "Nobody voted - the title stays vacant", no points, no Lottie. Let one
   player time out while drawing → their fighter is the grey "(no fighter)" doodle and the game continues.
6. After the last bout: "Blowout of the round" with the widest-margin board (skipped if no bout got a
   vote), then the host's Keep / Reset / I'M SO DONE. Round 2 must use fresh titles; a spectator joining
   between rounds arrives on the lowest score and draws next round. "I'M SO DONE" → winner/share-the-win
   banner.
