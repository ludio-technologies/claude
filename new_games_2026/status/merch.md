# Merch — build status (2026-09-20)

Retheme of Jackbox's **Tee K.O.** 3–10 players, 8 mins/round, tags `drawing game, creativity,
filler`. Everyone draws two designs and writes three slogans; the parts are dealt out to *other*
players, who each pair one design with one slogan into a T-shirt; the shirts are revealed and then
fight LEFT-vs-RIGHT in a bracket until one champion shirt remains.

## Where it is

| | |
|---|---|
| Staging setup | `8d167d97-f8e2-4f0f-9e8a-0c903272560f` on https://ptr.ludio.gg — name now **Merch** (was "Merch (WIP)", a Stitch Up copy) |
| Deck | none — no cards, no widget (picks are image/text votes, the reveal is notifications) |
| Bundle | `../setups/ludio-v1-engine-setup/dist/app.output.js` (no createCard/createCustomDeck/widget/dealDeck; same bundle as Stitch Up / Contour / Bingo) |
| Game JSON | `game_jsons/merch.json` — **0 errors / 0 warnings** (template stitch_up.json: 0 / 0) |
| Describe JSON | `game_jsons/merch_describe.json` — 0 / 0 |
| Generators | `scripts/merch/gen_merch_images.py` (Pillow art + Cloudinary upload, `/usr/bin/python3`), `gen_merch.py` (bank + kit → game JSON + describe JSON), `push_merch.py` (PATCH raw → PATCH describe → re-GET → diff; snapshots in `scripts/merch/staging_snapshots/`) |
| Content bank | `new_games_2026/content/merch.json` (landed while I was building — 100 drawing nudges + 40 slogan seeds, all kept) → `strings.Default.promptBank` / `seedBank`. Both are optional: a nudge is printed in each drawing question, a seed in each slogan question; the game never depends on the bank's size |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary, generated with Pillow, flat colour, no third-party art):
- banner 1080² — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/merch/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/merch/wallpaper.jpg
- shirt 800×800 (white tee on mint; the composite base) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/merch/shirt.png
- triptych 1200×480 (A/B/C panels for the design pick) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/merch/triptych.png
- versus 1760×900 (LEFT / RIGHT slots + VS badge for the bracket) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/merch/versus.png
- blank 800×480 "(no design)" fallback — https://res.cloudinary.com/liars-club/image/upload/v1789886023/drawings/merch_blank.png — **deliberately in the engine's `drawings/` folder** and referenced by its versioned URL, so it has the same URL shape as a real capture and the same substring offsets apply (Stitch Up pattern).

## The shirt composite — the URL template

Whiteboard captures are RGBA PNGs with a **transparent background** (checked on real captures in
`drawings/`: corner alpha 0), so a drawing overlays straight onto the white tee; the engine uploads
them to our cloud (`…/upload/v<ts>/drawings/<id>.png`), so the drawing is layered by public id
(`l_drawings:<id>`, no `l_fetch:`). All templates live in `strings.Default`:

```
fmtShirtLayers   (inner layers of one shirt; ($1) = drawing public id, ($2) = URL-encoded slogan)
  l_drawings:($1)/c_fit,w_360,h_216/fl_layer_apply,g_north,y_232/
  l_text:Arial_38_bold_center:($2),co_rgb:1F2937,w_370,c_fit/fl_layer_apply,g_north,y_475/

fmtShirtUrl        https://res.cloudinary.com/liars-club/image/upload/($1)images/zee_games/merch/shirt.png        ($1 = fmtShirtLayers)
fmtShirtNoTextUrl  …/upload/l_drawings:($1)/c_fit,w_360,h_216/fl_layer_apply,g_north,y_232/images/zee_games/merch/shirt.png   (preview during the slogan pick)
fmtTriptychUrl     …/upload/l_drawings:($1)/c_fit,w_340,h_204/fl_layer_apply,g_north,x_-380,y_150/l_drawings:($2)/…,g_north,y_150/l_drawings:($3)/…,g_north,x_380,y_150/images/zee_games/merch/triptych.png
fmtPairUrl         …/upload/l_images:zee_games:merch:shirt/($1)fl_layer_apply,g_north,x_-450,y_80/l_images:zee_games:merch:shirt/($2)fl_layer_apply,g_north,x_450,y_80/images/zee_games/merch/versus.png
                   ($1/$2 = the two shirts' fmtShirtLayers — nested layers, verified to render identically to absolute positioning)
```

Facts established against the live cloud (every variant fetched and opened with Pillow, 200 + RGB):
- **`w_370,c_fit` must be in the same component as `l_text`** — that wraps the text to 370 px. Put in
  its own component it *shrinks* the whole text instead (the first attempt rendered 8-px slogans).
- **Comma and slash must be double-encoded** in a text layer: `%2C` / `%2F` 404 ("Resource not
  found"), `%252C` / `%252F` render a literal `,` and `/`. `%25` for `%`, `%20` for space and single
  encoding for `? # & + : $ \ " ' ( ) < > | ; = @ [ ] { } ^ ` ~` all render. Letters, digits,
  `. ! * - _` and non-ASCII pass through raw (the browser percent-encodes UTF-8 itself; `café` rendered).
- An **empty** text layer makes Cloudinary emit an 800×845 RGBA oddity — so a slogan is never empty
  (fallback slogans, see below).

The engine has no URL-encoder and no string-replace, so the slogan is encoded **one character at a
time** in a flat `repeat` of `numPlayers × 40` iterations (`Encode slogans`): iteration r handles
character `r mod 40` of shirt `r div 40` via `substring` → lookup in `strings.urlEncodeMap` with the
character itself as the default → `formatString("($1)($2)")` append into `encSlogans[maker]`. Past
the end of a slogan `substring` yields `""` and nothing is appended. (`stringToList` exists in the
selector doc but its split rule is undocumented and no game uses it, so I did not risk it.)

Sample built with exactly the loop's formulas from two real captures (open these):
- one shirt (slogan `I survived the meeting, that could've been an email` → capped at 40, comma + apostrophe encoded):
  https://res.cloudinary.com/liars-club/image/upload/l_drawings:drawings_Tue%20Jun%2030%202026_a575e3da-a5a4-43ff-9f3e-e9fdeaa904e0_1782801254434/c_fit,w_360,h_216/fl_layer_apply,g_north,y_232/l_text:Arial_38_bold_center:I%20survived%20the%20meeting%252C%20that%20could%27ve%20be,co_rgb:1F2937,w_370,c_fit/fl_layer_apply,g_north,y_475/images/zee_games/merch/shirt.png
- a bracket pair (right slogan `50% off / everything?`):
  https://res.cloudinary.com/liars-club/image/upload/l_images:zee_games:merch:shirt/l_drawings:drawings_Tue%20Jun%2030%202026_a575e3da-a5a4-43ff-9f3e-e9fdeaa904e0_1782801254434/c_fit,w_360,h_216/fl_layer_apply,g_north,y_232/l_text:Arial_38_bold_center:I%20survived%20the%20meeting%252C%20that%20could%27ve%20be,co_rgb:1F2937,w_370,c_fit/fl_layer_apply,g_north,y_475/fl_layer_apply,g_north,x_-450,y_80/l_images:zee_games:merch:shirt/l_drawings:drawings_Tue%20Aug%2025%202026_651fdb2a-fd79-473e-a65d-17d12ff0d533_1787657196240/c_fit,w_360,h_216/fl_layer_apply,g_north,y_232/l_text:Arial_38_bold_center:50%25%20off%20%252F%20everything%3F,co_rgb:1F2937,w_370,c_fit/fl_layer_apply,g_north,y_475/fl_layer_apply,g_north,x_450,y_80/images/zee_games/merch/versus.png

Capture-URL surgery is Stitch Up's: prefix offset 51 (50 for `http://`) found by checking the first
5 chars, public id = `substring(off + 21, len − 4)`.

## What a round does

1. **Round setup** — `roundNumber`, `reset=false`, reset the capture dicts, `startClip`, 6-s "Round N" card.
2. **Design 1, Design 2** (Prepare → Draw → Finish, twice): *Prepare* (sequential `repeat`) builds
   spaIndex-aligned `drawQuestions` ("DESIGN 1 of 2 - draw ANYTHING for a T-shirt. Stuck? Try: a smug
   avocado."), `drawDurations` (60 s, or 1 s if disconnected) and `drawActors`. *Draw* (`parallel smart`):
   `createDrawing` private, landscape, capture, all tools + 11 colours; its saveValueInCache writes
   `draw<k>Urls[playerId] = lastActionResult.url` (blank fallback) — one inlined
   `setCachedObjectFieldValue`, no scratch vars in the branches (feedback_parallel_precompute_pattern).
   Green "done" highlight + a 4-s private "Design saved!" card with the capture.
3. **Write slogans** — three `createInput`s (text, private, 30 s, `get_all_values`, actors = players),
   question "SLOGAN k of 3 - short and printable. Need a start? I survived ___"; `defaultValue` =
   `fallbackSlogans[k]` ("THIS SPACE FOR RENT" / "NO COMMENT" / "I FORGOT TO WRITE A SLOGAN") so an AFK
   player still contributes; results → `slogans0/1/2` dicts keyed by player id.
4. **Deal** — two shuffled orders (`dealOrder`, `sloganOrder`), `k3 = 3` (or 1 with 3 players); 5-s
   "Build your shirt" card. **Prepare assembly** (`repeat`): the player at position q of `dealOrder`
   gets design 1 of q+1, design 2 of q+2 and design (q mod 2) of q+k3; slogans 1/2/3 of positions
   q+1 / q+2 / q+k3 of `sloganOrder` — never their own, three different authors at ≥ 4 players, and
   three distinct items at 3. Slogans are capped to 40 chars (empty → fallback). Builds `asmPidA/B/C`,
   `asmDrawerA/B/C`, `asmSloganA/B/C`, `asmWriterA/B/C`, `asmTriptych`, `asmDurations`, `asmActors`.
5. **Assemble** (`parallel smart`, the BLANK in 4 Words "Players choose word" pattern): vote 1
   "Pick a design" — `createVote target_poll`, private, targets `A/B/C`, `image` = the triptych with the
   three designs; vote 2 "Pick the words" — targets = the three slogans, `image` = the chosen design
   already on the tee. Both 30 s, `oneClick`, `postHandler randomSelectForOneAnswerTargetVote` (AFK →
   random pick, `lastActionResult` IS the list). Results go to `pickDraw[playerId]` /
   `pickSlogan[playerId]` as indexes. Green highlight + 4-s "Shirt submitted!" card with the words.
6. **Build shirts** (`repeat`) → **Encode slogans** (`repeat` N × 40, see above) → **Finish shirts**
   (`repeat`: `shirtLayers`, `shirtUrls`, labels "Shirt 3 - made by Ankit").
7. **Reveal** — 3-s intro, then one 5-s card per shirt: label, "Design by A, words by B: <slogan>",
   the composite, `soundboard.reveal`.
8. **Bracket** — `alive = shuffleList(0..N-1)`; `repeat N−1`: the first two in the queue face off on the
   versus board (`createVote` everyone, 20 s, targets LEFT / RIGHT, question "LEFT: <slogan> vs RIGHT:
   <slogan>", results hidden until close, 3-s result). Counts from `answersVoters`; **tie → coin flip**
   (`randomNumber`). Winner's maker `+1`, success sound + winner Lottie on their box; the loser is
   dropped and the winner appended (`alive = sublist(alive, 2) + winner`), so an odd count simply waits
   at the back — N−1 votes always leave exactly one shirt.
9. **Champion** — 8-s card with the shirt: "Made by M (+3). Design by D (+1), words by W (+1)"; three
   separate `updateScore`s (a player who is two of those gets both), Lottie on the crew, `createMoment`
   (list1 = maker, list2 = unique crew, mediaUrl = the shirt).
10. **Round end** caches `currentMinScore` → **End game?** (Emeralds host vote, `checkWinCondition`) →
    **Reset scores** → **End clip** → **Change players** (both spectator flags, empty).

Time at 8 players ≈ 120 s draw + 90 s slogans + 60 s picks + 45 s reveal + 7 × 23 s bracket + cards ≈ 8 min.

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format
  hoisted (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours
  dropped; 5 learner cards + `tutorial:false`.
- Play-again: Emeralds vote with hoisted title/question/targets/options; `playAgain`/`reset` svc left
  literal (validator parity). PostGame: Emeralds winner notification (`fmtWinnerLine`, `winsWord`,
  `shareWinWord`) + `endClip`. `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` in
  `beforeLoopActions`.
- 65 strings keys, every player-facing string included (plus `bannerImg`/`wallpaperImg`,
  `drawColors`, the five URL templates, `urlEncodeMap`, `blankCaptureUrl`, `fallbackSlogans`,
  `abcTargets/Options`, `leftRightTargets/Options`, `promptBank`, `seedBank`). `visualSettings` =
  cream `#FDF6E3` / ink `#1F2937` / pink `#E63976`; zero per-action colours.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via
  `allPlayers`, `setRole player`, score ← `currentMinScore`, `showScore`, `changeLayout`),
  `turnPlayerToSpectatorActions` (lists + layout), flags on the trailing empty group. Transitions only
  fire between rounds, so every per-round list is rebuilt for the new N.
- Layout: `HIGHLIGHT / VERTICAL / 50` on the first loop, no widget.

## Deviations / judgement calls / things I could not verify without a call

1. **Per-character encoding loop cost.** `Encode slogans` runs `numPlayers × 40` emptyAction
   iterations (≤ 400 at 10 players) between the picks and the reveal. Sequential repeats of ~150
   exist (Dodgeball's grid), but I have no timing data; if it visibly stalls, drop `SLOGAN_MAX` in
   `gen_merch.py` (32 is plenty for a shirt) or replace the loop with
   `listToString(listByDictionary(stringToList(text), map), delimiter "")` once someone confirms
   `stringToList` splits into characters (`listToString` with `""` is proven — Squaffle).
2. **`substring` / `getCachedObjectValue` edge behaviour** assumed: `substring` past the end returns
   `""` (JS semantics); a dict lookup with a one-character key like `"."`, `","`, `"0"` returns the
   value or falls back to `defaultValue` (the character itself). Same fallback either way for `.`.
3. **createInput result shape** — a dict `{playerId: text}` with `defaultValue` filled in for
   non-submitters (Who Said That / Handshake pattern; `defaultValue` passed as a cached dotted ref
   `fallbackSlogans.0`, unproven). A whitespace-only slogan is not caught (it would render as
   `%20%20…`, the odd 845-px case); an empty one is.
4. **Per-player private `createVote` with `image` inside a smart-parallel block** — the vote shape is
   BLANK in 4 Words' (prod), the `image` field is the trivia setups' (prod); the combination and a
   `computed.targets` list of *user-typed* strings are new. Two identical dealt slogans would both
   resolve to the first (`indexOf`) — harmless, and the three fallbacks are distinct.
5. **URL-shape assumption** (as Stitch Up): `lastActionResult.url` =
   `http(s)://res.cloudinary.com/liars-club/image/upload/v<10 digits>/drawings/<id>.png`. Spaces in
   ids stay `%20`. Anything else 404s the composites.
6. **Landscape whiteboard** (`vertical: false`, 5:3) to match the 360×216 chest slot. If the landscape
   canvas is awkward, switch to `vertical: true` and change `PRINT_W/H` in `gen_merch_images.py` to a
   4:5 slot (e.g. 240×300, `PRINT_Y` ~200, `TEXT_Y` ~520), re-run both generators + push.
7. **Bracket image size** — the versus board is 1760×900 inside a vote modal; the LEFT/RIGHT labels and
   VS badge are baked into the art, the slogans repeat in the question text. If it renders too small,
   the alternative is two 5-s notifications before each vote.
8. **Self-votes allowed** (Tee K.O. allows them) and **ties are a coin flip**. No "longest streak"
   second winner and no final-of-finals — one bracket per round, the play-again vote provides rounds.
9. **40-char cap truncates mid-word** ("could've be"); the tutorial and rules say "the first 40
   characters go on the shirt".
10. **Each drawing is offered to 1–2 makers, each slogan to exactly one** (rotation dealing); unused
    parts are not recycled into later rounds (Tee K.O. does that — skipped).
11. **Cloudinary first-render latency** ~1–2 s per new composite (nothing is pre-warmed): the reveal
    card or vote may open before its image lands. URL length ≤ ~800 chars for a pair.
12. **Non-ASCII / emoji** in slogans pass through raw; Cloudinary's Arial renders accents, emoji may be
    tofu.
13. The pre-created staging copy carried Stitch Up's name "(WIP)" and banner — replaced by the describe
    PATCH; its `testData` (4 test players with red/blue codemaster roles) was left untouched.
14. No memory note written (the brief's deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), round-start, "build your shirt", private "saved/submitted" confirmations (Frantic/Stitch Up precedent), reveal (the payoff), champion; bracket wins are sound + Lottie only.
- feedback_animatebox_empty_list → ✓ `bkWinMakerList`/`chCrew` are always ≥ 1 id.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed; own prompts/seeds, own art, own copy.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` in the welcome, `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip per round, endClip at round end and post-game.
- feedback_staging_upload_method → ✓ open API PATCH, round-trip verified.
- feedback_describe_required_fields / no_bold → ✓ five keys, "Merch Overview", `3-10` both fields, `8 mins/round` = `timePerRound`, no `<b>`, `icon.png`, fixed section names, `dist` url.
- feedback_end_of_round_three_option_vote → ✓ Emeralds verbatim (hoisted labels).
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards/one-off deals.
- feedback_parallel_block_patterns / feedback_parallel_precompute_pattern → ✓ per-player inputs precomputed into spaIndex-aligned lists (`drawActors`, `asmActors`, …); the only parallel writes are inlined `setCachedObjectFieldValue`s keyed by player id; no stage-level skip on the parallel groups.
- feedback_voteresult_shape → ✓ postHandler votes read `selectElement(lastActionResult, 0)`; the bracket reads `answersVoters`; `voteResult.0` never used.
- feedback_posthandlers_and_duration → ✓ postHandlers only on the two timed private picks; single-actor durations use the `allConnectedUsers` ifElse.
- feedback_cache_repeated_subexpressions → ✓ validator-clean (0 warnings).

## How to play-test it (Ankit)

1. ptr → New call → "Merch" → 3+ players → Start. Expect the cream/pink welcome with the banner, the host's tutorial mixVote, 5 readable cards that do not replay next round.
2. Round 1: two private landscape whiteboards in a row, each with "DESIGN k of 2 … Stuck? Try: <nudge>"; draw something, Submit → green box + "Design saved!" showing your capture. Then three slogan boxes (30 s each) with a "Need a start?" seed; type one with a comma, a slash and a `%` in it (e.g. `50% off, all day / night`) to exercise the encoder.
3. Assembly: "Pick a design" must show a triptych with THREE designs labelled A/B/C, **none of them yours**; "Pick the words" must list three slogans **not yours** with your chosen design already on the tee. Let one player time out on both picks — they still get a shirt (random picks).
4. After a pause (the encoding loop — note how long it takes with your player count), the reveal: one card per shirt, the drawing on the chest and the slogan under it **with punctuation intact**, credited to the right drawer/writer. A player who never drew should show the grey "(no design)" face.
5. Bracket: N−1 votes, each a LEFT/RIGHT board with two full shirts and the two slogans in the question; the winner's maker gets +1 with a sound + Lottie; check the last vote leaves exactly one shirt and the champion card credits maker (+3), designer (+1), writer (+1).
6. Host "Keep scores" → round 2 gets fresh nudges/seeds; "Reset scores" zeroes; "I'M SO DONE" ends with the winner/share-the-win banner. Have a spectator join between rounds and confirm they arrive on the lowest score and draw next round.
