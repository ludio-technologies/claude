# Photocopy — build status (2026-09-20)

Retheme of Gartic Phone's **Knock-Off** mode. 4–12 players, 6 mins/round, tags
`drawing game, creativity, filler`. Every round each player draws a creature from a prompt (60 s);
the drawing is then passed along a chain — each next player gets a **6-second glimpse** of it, it
vanishes, and they redraw it from memory on a blank canvas with a shrinking clock (45 → 30 → 20 →
15 s). Every chain becomes one "album" composite (original + copies in order), revealed one by one;
everyone votes for the funniest album and every artist on it scores 2.

## Where it is

| | |
|---|---|
| Staging setup | `d3f0ef35-ee8f-4b9f-9789-fed833c67ad1` on https://ptr.ludio.gg — name now **Photocopy** (was "Photocopy (WIP)", a Stitch Up copy) |
| Deck | none — no cards, no widget (the reveal is notifications, the vote is a text poll) |
| Bundle | `../setups/ludio-v1-engine-setup/dist/app.output.js` (no createCard/createCustomDeck/widget/dealDeck) |
| Game JSON | `game_jsons/photocopy.json` — **0 errors / 0 warnings** (template `stitch_up.json`: 0 / 0) |
| Describe JSON | `game_jsons/photocopy_describe.json` — 0 / 0 |
| Generators | `scripts/photocopy/gen_photocopy_images.py` (Pillow art + Cloudinary upload, `/usr/bin/python3`), `gen_photocopy.py` (bank + kit → game JSON + describe JSON), `push_photocopy.py` (PATCH raw → PATCH describe → re-GET → diff; snapshots in `scripts/photocopy/staging_snapshots/`) |
| Content bank | reuses `new_games_2026/content/stitch_up.json` — 150 creature prompts, loaded as `strings.Default.promptBank` (never written; `unusedPrompts` is the consumed copy, refilled when fewer than N are left) |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all describe fields equal |

Assets (Cloudinary, generated with Pillow, flat colour, no third-party art):
- banner 1080² — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/photocopy/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/photocopy/wallpaper.jpg
- album bases (the bottom layer of every chain composite; white slots labelled ORIGINAL / COPY 1 …):
  - album3 1760×1188 (2×2, 3 slots + logo cell) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/photocopy/album3.png
  - album4 1760×1188 (2×2, 4 slots) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/photocopy/album4.png
  - album5 2640×1188 (3×2, 5 slots + logo cell) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/photocopy/album5.png
- "PAPER JAM" 800×480 placeholder for a missing capture — https://res.cloudinary.com/liars-club/image/upload/v1789891342/drawings/photocopy_missing.png — **deliberately in the engine's `drawings/` folder** and referenced by its versioned URL, so it has the same URL shape as a real capture and the same substring offsets apply.

## Album format — decided: one Cloudinary composite per chain (a labelled 2-row grid), not per-step cards

- Per-step cards would cost N × S × 4 s (up to 12 × 5 × 4 = 240 s at 12 players) and split the joke
  across popups. One card per chain is 7 s × N (84 s max) and shows the whole degradation at once.
- A single horizontal strip of five 5:3 canvases is ~8:1 and renders as a thumbnail row; a 2-row grid
  gives panels twice as large at the same display width. So the "strip" is a grid: 2×2 for 3–4
  drawings, 3×2 for 5, picked by `steps` (`fmtAlbum3/4/5` in strings, chosen in Round setup).
- Captures are overlaid by public id onto the album base (which is the URL's bottom layer):
  `…/upload/l_drawings:<id>/c_pad,w_800,h_480,b_white/fl_layer_apply,g_north_west,x_40,y_96/` (× steps)
  `…/images/zee_games/photocopy/album<steps>.png`. `c_pad` keeps each capture's aspect ratio
  whatever size the whiteboard captured at (landscape 657×394 / portrait 730×913 both seen in the
  `drawings/` folder), so the layout is correct in either orientation.
- Sample built from real captures with exactly the game's template, fetched and opened with Pillow
  before shipping (HTTP 200, PNG RGB 2640×1188 for album5; album3/4 also 200 and 1760×1188):
  https://res.cloudinary.com/liars-club/image/upload/l_drawings:drawings_Tue%20Jun%2030%202026_a575e3da-a5a4-43ff-9f3e-e9fdeaa904e0_1782801254434/c_pad,w_800,h_480,b_white/fl_layer_apply,g_north_west,x_40,y_96/l_drawings:drawings_Tue%20Aug%2025%202026_651fdb2a-fd79-473e-a65d-17d12ff0d533_1787657196240/c_pad,w_800,h_480,b_white/fl_layer_apply,g_north_west,x_920,y_96/l_drawings:photocopy_missing/c_pad,w_800,h_480,b_white/fl_layer_apply,g_north_west,x_1800,y_96/l_drawings:drawings_Tue%20Jun%2030%202026_a575e3da-a5a4-43ff-9f3e-e9fdeaa904e0_1782801254434/c_pad,w_800,h_480,b_white/fl_layer_apply,g_north_west,x_40,y_668/l_drawings:drawings_Tue%20Aug%2025%202026_651fdb2a-fd79-473e-a65d-17d12ff0d533_1787657196240/c_pad,w_800,h_480,b_white/fl_layer_apply,g_north_west,x_920,y_668/images/zee_games/photocopy/album5.png
  (slot 3 is the paper-jam fallback.) Capture public ids keep their `%20`s, as in Stitch Up/Merch.

## What a round does

1. **Round setup** — `roundNumber`, `reset=false`, `smallGroup = N ≤ 6`, **`steps = min(N − 1, 5)`**
   (4 players → 3 drawings, 5 → 4, 6+ → 5), `albumFmt`, `playersTwice = concat(players, players)`,
   shuffle/refill prompts, `roundPrompts` = N of them, `chainUrls = {}`, `step = 0`,
   `isOriginal = true`, `startClip`, 6-s "Round N" card.
2. **The step loop** — a `[]` action loop (Bingo's shipped pattern: smart-parallel `createDrawing`
   inside `[]`), three groups per iteration:
   - *Prepare step* (`repeat numPlayers`): player p draws chain `(p + N − step) mod N`; builds
     spaIndex-aligned lists `drawChains`, `drawQuestions` ("Draw a rockstar octopus…" for the
     original, "Photocopy number 2: redraw the picture you just glimpsed… You have 30 seconds." for
     copies — **copiers never see the prompt**, like Knock-Off), `drawGlimpses` (the previous
     step's capture URL for this chain, paper-jam fallback), `drawDurations` (`stepDurations[step]`,
     or 1 s if that player is disconnected).
   - *Draw step* (`parallel smart qnt numPlayers`): a **6-s private "MEMORIZE THIS!" notification
     with the previous drawing** (skipped on step 0 via per-action `skipCondition: isOriginal`;
     Enigma and Knockout ship notification-then-input inside parallel groups), then `createDrawing`
     (private, capture, blank canvas, `get_all`, tools + 11 colours) whose saveValueInCache writes
     `chainUrls["<chain>_<step>"] = lastActionResult.url` in one inlined `setCachedObjectFieldValue`,
     then a green "done" highlight.
   - *Finish step*: `removeAllHighlights`, `step++`, `isOriginal=false`,
     **`isActionLoop = step < steps`**, clear the four lists.
3. **Build albums** (`repeat numPlayers`): the five capture URLs of chain i (`chainUrls["i_0"…"i_4"]`,
   missing → paper jam), their public ids via `substring`, the composite through `albumFmt`
   (unused `($4)`/`($5)` args are harmless), the label `"3. a cowboy penguin"`.
   Artists of chain i = `sublist(playersTwice, i, i + steps)` (computed where needed).
4. **Reveal** (`repeat numPlayers`): one 7-s card per album — header = label, text "Original by A,
   then photocopied by B, C and D", image = composite, `soundboard.reveal`.
5. **Vote**: `createVote target_poll`, targets = the N labels, 30 s, one click, `get_all_votes`.
   **Tally**: voters per label from `answersVoters`, minus that chain's artists unless `smallGroup`.
   **Award winners** (`repeat`, per-action skips): every chain with the max count (> 0) →
   `updateScore +2` to its artists (distinct ids since steps ≤ N − 1), `animateBox`, an 8-s
   "Funniest album" card with the composite, `createMoment` (list1 = list2 = the artists,
   `mediaUrl` = the composite). **No votes** card if the max is 0.
6. **Round end** caches `currentMinScore` → **End game?** (Emeralds host vote, `checkWinCondition`)
   → **Reset scores** → **End clip** → **Change players** (both spectator flags, empty).

## Standard kit / hoisting

- Tutorial: Enigma mixVote with hoisted title / `poll.targets` / options / question format, colours
  dropped; 5 learner cards + `tutorial:false`.
- Play-again: Emeralds vote with hoisted title/question/targets/options; `playAgain`/`reset` svc left
  literal (validator parity). PostGame: Emeralds winner notification (`fmtWinnerLine`, `winsWord`,
  `shareWinWord`) + `endClip`. `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` in
  `beforeLoopActions`.
- 51 strings keys, every player-facing string included (plus `bannerImg`/`wallpaperImg`,
  `drawColors`, `stepDurations`, `maxSteps`, `glimpseSeconds`, `fmtAlbum3/4/5`,
  `missingCaptureUrl`, `promptBank`); none is ever written by a saveValueInCache, none unreferenced.
  `visualSettings` = paper `#F4F6F8` / toner `#1B1F24` / copier-cyan `#00B4D8`; zero per-action colours.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via
  `allPlayers`, `setRole player`, score ← `currentMinScore`, `showScore`, `changeLayout`),
  `turnPlayerToSpectatorActions` (lists + layout), flags on the trailing empty group. Transitions
  only fire between rounds, so `steps`/`playersTwice`/the chain maths always see a stable N.
- Layout: `HIGHLIGHT / VERTICAL / 50` on the first loop, no widget.

## Deviations / judgement calls / unverified engine assumptions

Inherited from Stitch Up (none of waves 1–3 is play-tested yet — still unverified):

1. **Landscape whiteboard (`vertical: false`)** — every shipped drawing game uses `vertical: true`;
   I have not seen the landscape UI. The album grid is built for 5:3 cells. **If it looks bad**:
   set `VERTICAL = True` in `gen_photocopy_images.py`, re-run it (cells become 600×750 portrait,
   the album bases re-render), then `gen_photocopy.py` + `push_photocopy.py`. `c_pad` means the
   composite is correct in either orientation even without that change.
2. **Capture URL shape** — the composite depends on `lastActionResult.url` being
   `http(s)://res.cloudinary.com/liars-club/image/upload/v<10 digits>/drawings/<id>.png` (what the
   Admin API lists for every capture). http/https is handled; nothing else is.
3. **Disconnected / non-drawing players** — a branch whose actor is disconnected runs for 1 s; if no
   `url` comes back, that slot shows the "PAPER JAM" card and the next copier is asked to copy it
   (the card tells them to draw anything). Whether a capture happens on a 1-s timeout is unverified.
4. **Concurrent `setCachedObjectFieldValue` on one dict** from parallel branches (Stitch Up
   `seg<k>Urls`, Frantic `drawingMap` do the same; keys are distinct per branch).
5. **`createVote` with up to 12 text targets** (`vertical: true`), untested at that width.
6. **`createMoment` with `mediaUrl` from cache** (the composite), not a `takeWidgetScreenshot`.
7. **Cloudinary first-render latency** ~1–2 s per new composite (nothing is pre-warmed); a reveal
   card may open before its image lands.

New in this build:

8. **Steps per chain = `min(N − 1, 5)`**, not the brief's "4 hops (or numPlayers, capped at 5)".
   With steps = N every player is on every chain, the vote can only be a self-vote and everyone
   scores +2 every round; N − 1 keeps at least one non-artist per chain. Timers `stepDurations =
   [60, 45, 30, 20, 15]` (a 5th value for the 5-drawing chains).
9. **Self-votes count at ≤ 6 players** (`smallGroup`); at 6 each player is off exactly one chain, so
   banning self-votes would force the vote. At 7+ votes for your own albums are dropped in the
   tally (the vote UI cannot hide options per voter); the vote question says which rule is on.
10. **Glimpse = a 6-s private `createNotification` before `createDrawing` in the same parallel
    branch**, blocking for its duration (the tutorial/Enigma/Knockout precedent). Assumption: a
    per-branch notification with `duration` blocks that branch and auto-closes; if it did not
    block, the canvas would open under the glimpse — the picture would still be "shown briefly".
    Spectators receive every notification (engine rule), so a spectator sees N glimpse popups at
    once — cosmetic, same class as Stitch Up's per-drawer "Got it" cards.
11. **`[]` action loop with `isActionLoop = lessThan(step, steps)`**, `step` maintained in cache (not
    `loopIndex`); the smart-parallel group inside it carries no group-level skip (per-action skip
    on the glimpse only). Bingo ships this shape; Braggart sets `isActionLoop` to a computed
    boolean the same way.
12. **`chainUrls` keys are built with `formatString("($1)_($2)", chain, step)`** — numeric args
    into a string key, read back with the same builder. Trivia's `round($1)Questions` is the
    precedent for identifier templates; unverified that the dict lookup returns the same key
    string the write used (if not, every slot shows PAPER JAM — the fallback path, not a crash).
13. **Copiers do not see the prompt** (Knock-Off shows only the picture); the prompt appears in the
    album label at the reveal. The brief did not say either way.
14. **No per-drawer "Got it" confirmation** after each drawing (Stitch Up has one): the next
    player's glimpse is the proof the capture worked, and it saves 5 s per step.
15. `minValue`/`concat`/`sublist` selectors are used for `steps`, `playersTwice` and the artist
    lists — all in the validator's selector table, `sublist` end is exclusive (Stitch Up's prompt
    split relies on the same).
16. The pre-created staging copy carried Stitch Up's name "(WIP)" and banner — replaced by the
    describe PATCH. Its `testData` (4 test players with red/blue codemaster roles) was left
    untouched; it does not affect play.
17. No memory note written (the brief's deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), 1 round-start, the glimpses (the mechanic), the reveal (the payoff), winner/no-votes card, post-game.
- feedback_animatebox_empty_list → ✓ the only animateBox is skipped unless `aWin`, and `aArtists` always has `steps` ≥ 3 ids.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed; own prompts (shared bank), own art, own copy.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` in the welcome, `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip per round, endClip at round end and post-game.
- feedback_staging_upload_method → ✓ open API PATCH, round-trip verified.
- feedback_describe_required_fields / no_bold → ✓ five keys, "Photocopy Overview", `4-12` both fields, `6 mins/round` = `timePerRound`, no `<b>`, `icon.png`, fixed section names.
- feedback_end_of_round_three_option_vote → ✓ Emeralds verbatim (hoisted labels).
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards/one-off deals.
- feedback_parallel_block_patterns / feedback_parallel_precompute_pattern → ✓ per-player inputs precomputed into spaIndex-aligned lists; the only parallel write is one inlined `setCachedObjectFieldValue` with a distinct key per branch; no group-level skip on the parallel group.
- feedback_voteresult_shape → ✓ result read via `answersVoters` dict, never `voteResult.0`.
- feedback_cache_repeated_subexpressions → ✓ validator-clean (0 warnings).
- feedback-no-live-playtesting → ✓ nothing opened on ptr; try.ludio.gg never touched.

## How to play-test it (Ankit)

1. ptr → New call → "Photocopy" → 4+ players → Start. Expect the paper/cyan welcome with the copier banner, then the host's tutorial mixVote; the 5 cards should read well and not replay next round.
2. Round 1: everyone gets a private landscape whiteboard reading "Draw <prompt>. Keep it bold and clear…", 60 s. **Check the landscape canvas is a sensible size** (deviation 1).
3. Submit: your box goes green. When everyone is in, each player should get a 6-s "MEMORIZE THIS!" popup showing **someone else's** drawing, which closes by itself and is followed by a blank canvas reading "Photocopy number 1: redraw the picture you just glimpsed… You have 45 seconds." — no prompt text. Confirm the popup blocks until the canvas opens (deviation 10) and that copy 2 gets 30 s.
4. With 4 players expect 3 drawings per chain (60/45/30), with 6+ five (60/45/30/20/15). After the last step: N album cards, each a labelled grid ORIGINAL → COPY 1 → … with "Original by A, then photocopied by B, C and D" — check the slots match the order and that no slot shows PAPER JAM when everyone drew (deviation 12).
5. Vote (30 s, one click): with 7+ players vote for an album you drew on and confirm it is not counted; the winner card names its artists, each gets +2, and the Lottie plays on their boxes. With ≤ 6 players self-votes should count.
6. Host "Keep scores" → round 2 gets fresh prompts; "Reset scores" zeroes; "I'M SO DONE" ends with the winner/share-the-win banner. Have a spectator join between rounds and confirm they arrive on the lowest score and draw in the next round.
