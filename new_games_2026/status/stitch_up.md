# Stitch Up — build status (2026-09-20)

Retheme of Gartic Phone's **Exquisite Corpse** mode. 3–12 players, 8 mins/round, tags
`drawing game, creativity, filler`. Every round each player starts one creature (prompt from
the bank, e.g. "a rockstar octopus"); three different artists draw its head, torso and legs,
each seeing only a thin strip of the previous part. The parts are stitched into one image,
revealed one by one, everyone votes for the best creature, and its three artists score 2 each.

## Where it is

| | |
|---|---|
| Staging setup | `6bf5e0fd-ef45-405a-998c-f89d6671d68d` on https://ptr.ludio.gg — name now **Stitch Up** (was "Stitch Up (WIP)", a Sketchophone copy) |
| Deck | none — no cards, no widget (the reveal is notifications, the vote is a text poll) |
| Bundle | `../setups/ludio-v1-engine-setup/dist/app.output.js` — **changed from the template's `dist_cards`**: the game uses no createCard/createCustomDeck/widget/dealDeck. `dist` runs `createDrawing` fine (Contour, Sketch Off, Bingo are on it) |
| Game JSON | `game_jsons/stitch_up.json` — **0 errors / 0 warnings** (template baseline sketchophone.json: 2 / 4) |
| Describe JSON | `game_jsons/stitch_up_describe.json` — 0 / 0 |
| Generators | `scripts/stitch_up/gen_stitch_up_images.py` (Pillow art + Cloudinary upload, `/usr/bin/python3`), `gen_stitch_up.py` (bank + kit → game JSON + describe JSON), `push_stitch_up.py` (PATCH raw → PATCH describe → re-GET → diff; snapshots in `scripts/stitch_up/staging_snapshots/`) |
| Content bank | `new_games_2026/content/stitch_up.json` — 150 prompts, all kept, loaded as `strings.Default.promptBank` (never written; `unusedPrompts` is the consumed copy, refilled when fewer than N are left) |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all describe fields equal |

Assets (Cloudinary, generated with Pillow, flat colour, no third-party art):
- banner 1080² — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/stitch_up/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/stitch_up/wallpaper.jpg
- guide 800×480 (transparent, dashed stitch line 48 px above the bottom) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/stitch_up/guide.png
- blank 800×480 (fully transparent fallback for a missing capture) — https://res.cloudinary.com/liars-club/image/upload/v1789881028/drawings/stitch_up_blank.png — **deliberately in the engine's `drawings/` folder** and referenced by its versioned URL, so it has the same URL shape as a real capture and the same substring offsets apply (see below).

## The two technical questions from the brief

**1. Does `createDrawing` take a background image?** Yes: the optional field is **`defaultImage`** (Actions doc; the validator lists it; `game_jsons/contour.json` passes the previous capture's raw URL as `defaultImage` and gets a cumulative drawing). It accepts an image alias or a raw URL. And a capture **includes** the default image (Contour's whole mechanic depends on it; I also found landscape captures in the `drawings/` folder with a photo background baked in). So the strip is painted straight onto the next artist's canvas — no extra notification before each drawing.

**2. Where do captures live, and the transform strings.** `capture: true` uploads to **our own cloud**:

```
https://res.cloudinary.com/liars-club/image/upload/v1789869591/drawings/drawings_Sat%20Sep%2019%202026_<uuid>_<ms>.png
^ prefix, 51 chars (50 if the engine ever hands back http://)   ^ +21 = public id inside drawings/   ^ -4 = ".png"
```

Canvas sizes vary per player (landscape whiteboards capture at 5:3 — 657×394, 540×324; portrait at
4:5 — 730×913, 494×618), so every segment is first normalised to **800×480**. Because captures are on
the same cloud, no `l_fetch:`/base64 is needed: segments 2 and 3 are overlaid by public id
(`l_drawings:<id>`, folder slash → colon). The engine has no string-replace, so the URL surgery is
`substring` at fixed offsets (`prepPrevOff` = 51 or 50 by checking the first 5 chars for "https").
Both templates are strings keys (`fmtStripUrl`, `fmtCompositeUrl`) so the geometry is tweakable
without touching the loop:

- **Strip painted on the next canvas** (bottom 48 px of the previous part at the top, transparent
  elsewhere, plus the guide line):
  `…/upload/c_scale,w_800,h_480/c_crop,w_800,h_48,g_south/c_pad,w_800,h_480,g_north/l_images:zee_games:stitch_up:guide/fl_layer_apply/v1789869591/drawings/<id>.png`
- **Stitched creature** (800×1344; part 1 in full, parts 2–3 cropped to their lower 432 px and placed
  flush below — so it is correct whether or not a capture includes the inherited strip):
  `…/upload/c_scale,w_800,h_480/c_pad,w_800,h_1344,g_north,b_white/l_drawings:<id2>/c_scale,w_800,h_480/c_crop,w_800,h_432,g_south/fl_layer_apply,g_north,y_480/l_drawings:<id3>/c_scale,w_800,h_480/c_crop,w_800,h_432,g_south/fl_layer_apply,g_north,y_912/v<ts1>/drawings/<id1>.png`

One to eyeball (real captures from the `drawings/` folder, built with exactly the formulas the loop uses — spaces in ids stay `%20`):
https://res.cloudinary.com/liars-club/image/upload/c_scale,w_800,h_480/c_pad,w_800,h_1344,g_north,b_white/l_drawings:stitch_up_blank/c_scale,w_800,h_480/c_crop,w_800,h_432,g_south/fl_layer_apply,g_north,y_480/l_drawings:drawings_Tue%20Jun%2030%202026_a575e3da-a5a4-43ff-9f3e-e9fdeaa904e0_1782801254434/c_scale,w_800,h_480/c_crop,w_800,h_432,g_south/fl_layer_apply,g_north,y_912/v1787657197/drawings/drawings_Tue%20Aug%2025%202026_651fdb2a-fd79-473e-a65d-17d12ff0d533_1787657196240.png
(top = a real capture, middle = the blank fallback, bottom = another real capture.) Every variant was
fetched and opened with Pillow before shipping (200, RGB 800×1344; the strip is RGBA 800×480).

## What a round does

1. **Round setup** — `roundNumber`, `reset=false`, `smallGroup = numPlayers ≤ 4`, shuffle the
   remaining prompts (refill from `promptBank` when fewer than N are left), `roundPrompts` = N of them,
   reset the per-round dicts/lists (`seg0Urls/seg1Urls/seg2Urls` = `{}`), `startClip`, 6-s "Round N" card.
2. **Per segment k = head / torso / legs** (three groups each):
   - *Prepare* (sequential `repeat numPlayers`): for player p the chain is `(p + N − k) mod N`; builds
     four spaIndex-aligned lists — `drawChains`, `drawQuestions` ("TORSO of a rockstar octopus. The
     marks at the top are the bottom of the head…"), `drawDefaults` (the `guide` alias for heads,
     else the strip URL of `seg(k−1)Urls[chain]`, blank fallback), `drawDurations` (90 s, or 1 s if
     that player is disconnected). Precomputing here keeps the parallel branches free of shared
     scratch vars (feedback_parallel_precompute_pattern).
   - *Draw* (`parallel smart qnt numPlayers`): `createDrawing` private, `capture`, `get_all`, tools +
     11 shared colours, `defaultImage` from the list; its saveValueInCache writes
     `seg<k>Urls[chain] = lastActionResult.url` (blank if missing) in one inlined
     `setCachedObjectFieldValue` (the Frantic `drawingMap` pattern). Then a green "done" highlight on
     that player and a 5-s private "Got it! This is what you passed on" card with their capture.
   - *Finish*: `removeAllHighlights`, clear the four lists.
3. **Build creatures** (`repeat numPlayers`): composite URL per chain, label `"3. a cowboy penguin"`,
   and the three drawer lists `headDrawers / torsoDrawers / legDrawers` (chain i = players[i],
   players[i+1], players[i+2] mod N).
4. **Reveal** (`repeat numPlayers`): one 8-s notification per creature — header = label, text
   "Head by A, torso by B, legs by C", image = composite, `soundboard.reveal`.
5. **Vote**: `createVote target_poll`, targets = the N labels, 30 s, one click, `get_all_votes`,
   results hidden until close. **Tally** (`repeat`): voters per label from `answersVoters`, minus that
   chain's three drawers (self-votes are kept when `smallGroup`, since at N = 3 every player drew on
   every creature). **Award winners** (`repeat`, per-action skips): every chain with the max count
   (> 0) → `updateScore +2` to its three drawers (one action per chain, so nobody is listed twice),
   `animateBox` winner, an 8-s "Best creature" card with the composite and vote count, and a
   `createMoment` (list1 = list2 = the three drawers, `mediaUrl` = the composite — no widget or
   screenshot needed). **No votes** card if the max is 0.
6. **Round end** caches `currentMinScore` → **End game?** (Emeralds host vote, `checkWinCondition`)
   → **Reset scores** → **End clip** → **Change players** (both spectator flags, empty).

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format
  hoisted (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours
  dropped; 5 learner cards + `tutorial:false`.
- Play-again: Emeralds vote with hoisted title/question/targets/options; `playAgain`/`reset` svc left
  literal (validator parity). PostGame: Emeralds winner notification (`fmtWinnerLine`, `winsWord`,
  `shareWinWord`) + `endClip`. `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` in
  `beforeLoopActions`.
- 49 strings keys, every player-facing string included (plus `bannerImg`/`wallpaperImg`/`guideImg`,
  `drawColors`, the two URL templates, `blankCaptureUrl`, `promptBank`). `visualSettings` = cream
  `#FFF4E0` / ink `#2B2D42` / coral `#E76F51`; zero per-action colours.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via
  `allPlayers`, `setRole player`, score ← `currentMinScore`, `showScore`, `changeLayout`),
  `turnPlayerToSpectatorActions` (lists + layout), flags on the trailing empty group. Transitions only
  fire between rounds, so the chain maths always sees a stable N.
- Layout: `HIGHLIGHT / VERTICAL / 50` on the first loop (Sketch Off / Frantic), no widget.

## Deviations / judgement calls / things I could not verify without a call

1. **Landscape whiteboard (`vertical: false`).** Every shipped drawing game sets `vertical: true`
   (4:5 canvas). I chose landscape because a 3-stack of 4:5 canvases is a 600×2170 needle (ratio 0.28)
   that would render tiny in a notification, whereas 5:3 canvases stitch to 800×1344 (0.6 — Gartic's
   own 758×1240). Landscape captures exist in the `drawings/` folder at a consistent 5:3, but I have
   not seen the landscape whiteboard UI. **If it looks bad**: set `VERTICAL = True` in
   `gen_stitch_up_images.py`, re-run it (geometry becomes 600×750, strip 60) and re-run
   `gen_stitch_up.py` + `push_stitch_up.py`; everything else follows.
2. **The guide line is baked into every capture** (captures include `defaultImage`). It is a faint
   grey dashed line, so each stitched creature shows a faint seam at the joins — on-theme for
   "Stitch Up", but if Ankit hates it, delete the overlay from `guide()` (or the `l_images:…guide`
   layer in `fmtStripUrl`) and rely on the question text.
3. **URL-shape assumption.** The composite depends on `lastActionResult.url` being
   `http(s)://res.cloudinary.com/liars-club/image/upload/v<10 digits>/drawings/<id>.png` (what the
   Admin API lists for every capture — 15,000+ of them). If the engine ever returns a URL without the
   version segment, or from a different folder, the strip/composite will 404. The http/https case is
   handled; nothing else is.
4. **Disconnected / non-drawing players.** A branch whose actor is disconnected runs for 1 s; if the
   engine then produces no `url`, the chain gets the transparent blank for that part (the game
   continues with a gap). Whether a client-side capture happens at all on a 1-s timeout is unverified.
5. **Numeric dict keys.** `seg<k>Urls` is keyed by the chain index (a number) via
   `setCachedObjectFieldValue` / `getCachedObjectValue`. Emeralds reads a string-keyed dict with a
   numeric `remainder(...)` key, so coercion works on reads; writes with a numeric key are assumed
   to coerce the same way.
6. **Self-vote rule relaxed at ≤ 4 players** (spec says "can't vote for chains they drew on"; at N = 3
   that leaves nobody able to vote, at N = 4 exactly one option each). The vote question says which
   rule is in force; the tally enforces it (votes for your own creature are simply not counted at
   ≥ 5 players — the vote UI can't hide options per voter).
7. **Ties** — every chain with the max count wins and pays out; a player on two winning chains gets
   +2 twice (separate actions). Fine for a filler.
8. **Reveal pacing** — N × 8 s (96 s at 12 players) plus a first-load delay per composite while
   Cloudinary derives it (~1–2 s, not pre-warmed; the notification may open before the image lands).
9. **`createVote` with 12 text targets** (`vertical: true`, no `pollVoteTargetsOptions`, like the
   trivia setups) — untested at that width.
10. **`createMoment` per winning creature** with `mediaUrl` = the composite URL from cache (the
    validator only insists on `takeWidgetScreenshot` adjacency when `lastActionResult` is used).
11. The pre-created staging copy carried Sketchophone's name "(WIP)", banner, `dist_cards` url and
    `word game / played in teams` tags — all replaced by the describe PATCH. Its `testData` (4 test
    players with red/blue codemaster roles) was left untouched; it does not affect play.
12. No memory note written (the brief's deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), 1 round-start, 1 private "got it" per drawing (Frantic rev-3 precedent), the reveal (the payoff), winner/no-votes card, post-game.
- feedback_animatebox_empty_list → ✓ the only animateBox is skipped unless `aWin`, and `aDrawers` is always 3 ids.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed; own prompts, own art, own copy.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` in the welcome, `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip per round, endClip at round end and post-game.
- feedback_staging_upload_method → ✓ open API PATCH, round-trip verified.
- feedback_describe_required_fields / no_bold → ✓ five keys, "Stitch Up Overview", `3-12` both fields, `8 mins/round` = `timePerRound`, no `<b>`, `icon.png`, fixed section names.
- feedback_end_of_round_three_option_vote → ✓ Emeralds verbatim (hoisted labels).
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards/one-off deals.
- feedback_parallel_block_patterns / feedback_parallel_precompute_pattern → ✓ per-player inputs precomputed into spaIndex-aligned lists; the only parallel write is one inlined `setCachedObjectFieldValue` with a distinct key per branch; no stage-level skip on the parallel groups.
- feedback_voteresult_shape → ✓ result read via `answersVoters` dict, never `voteResult.0`.
- feedback_cache_repeated_subexpressions → ✓ validator-clean (0 warnings).

## How to play-test it (Ankit)

1. ptr → New call → "Stitch Up" → 3+ players → Start. Expect the cream/coral welcome with the banner, then the host's tutorial mixVote; the 5 cards should read well and not replay next round.
2. Round 1: everyone gets a private landscape whiteboard with "HEAD of <prompt>" and a faint dashed line near the bottom. **Check the landscape canvas is a sensible size** (deviation 1) and that the dashed line is visible.
3. Draw a head whose neck crosses the dashed line and Submit: your box goes green, you get "Got it!" with your capture. When everyone is in, the torso canvas must show a thin strip of *someone else's* head at the very top (the strip is `defaultImage` — if the canvas is empty, the strip URL is the thing to look at) and a new prompt.
4. After the legs: N reveal cards, each an 800×1344 stitched creature with "Head by A, torso by B, legs by C" — check the three parts line up at the seams and that heads/torsos/legs really came from three different players.
5. Vote (30 s, one click): with 5+ players, vote for a creature you drew on and confirm it is not counted; the winner card names its three artists, each gets +2, and the Lottie plays on their boxes. With 3–4 players self-votes should count.
6. Host "Keep scores" → round 2 gets fresh prompts; "Reset scores" zeroes; "I'M SO DONE" ends with the winner/share-the-win banner. Have a spectator join between rounds and confirm they arrive on the lowest score and draw in the next round.
