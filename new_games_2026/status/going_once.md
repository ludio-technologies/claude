# Going Once — build status (2026-09-20)

Retheme of Jackbox's **Bidiots**. 3–8 players, 8 mins/round, tags `drawing game, creativity,
filler`. Everyone paints two pictures from private titles; every picture becomes a lot in a
sealed-bid art auction with a hidden value; before each lot one player gets a true tip and
another a false one; net worth (coins + art owned) wins the round.

## Where it is

| | |
|---|---|
| Staging setup | `aff31d73-1704-437d-b240-23bcac9a09cd` on https://ptr.ludio.gg — name now **Going Once** (was "Going Once (WIP)", a Merch copy with Merch's banner) |
| Deck | none — no cards, no widget (lots are framed Cloudinary composites shown in the bid input and the reveal notifications) |
| Bundle | `../setups/ludio-v1-engine-setup/dist/app.output.js` (no createCard/createCustomDeck/widget/dealDeck; same as Merch) |
| Game JSON | `game_jsons/going_once.json` — **0 errors / 0 warnings** (templates `merch.json` 0/0, `old_money.json` 0/0) |
| Describe JSON | `game_jsons/going_once_describe.json` — 0 / 0; tags `drawing game, creativity, filler`; `3-8`; `8 mins/round` = `timePerRound` |
| Generators | `scripts/going_once/gen_going_once_images.py` (Pillow art + Cloudinary upload, `/usr/bin/python3`), `gen_going_once.py` (bank + kit → game JSON + describe JSON), `push_going_once.py` (PATCH raw → PATCH describe → re-GET → diff; `--verify` for diff only; snapshots in `scripts/going_once/staging_snapshots/`) |
| Content bank | `new_games_2026/content/going_once.json` — 150 prompts → `strings.Default.goingOnceBank` (strings, drawn without replacement across the night, refilled only when a round could not be served); 30 tips → `artistTips` (10, `($artist)` → `($1)`), `artistTipsNeg` (the 1 "NOT by" template), `valueTips` (10, `($value)` → `($1)`), `valueTipsUp` (3: a false version must quote a HIGHER value — "at least", "do not pay more than", "under X you have done well"), `valueTipsDown` (1: "no more than"), `rankTips` (10, verbatim; each mapped at build time to a per-lot stat — the generator fails if a template it cannot classify is added) |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary, generated with Pillow, flat colour, no third-party art; live bytes sha-verified):
- banner 1080² — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/going_once/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/going_once/wallpaper.jpg
- frame 960×640 (gilt frame, white canvas; every lot is this + the capture) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/going_once/frame.png
- blank 800×480 "(the artist never showed up)" fallback — https://res.cloudinary.com/liars-club/image/upload/v1789892185/drawings/going_once_blank.png — **deliberately in the engine's `drawings/` folder**, referenced by its versioned URL, so it has the same URL shape as a real capture and the same substring offsets apply (Merch / Stitch Up pattern)

Lot composite (verified against the live cloud with a real capture and with the blank — 960×640, the
drawing centred on the white canvas):
`…/upload/l_drawings:<id>/c_fit,w_800,h_480/fl_layer_apply,g_center/images/zee_games/going_once/frame.png`
(`strings.Default.fmtLotUrl`; `<id>` = `substring(url, off+21, len−4)`, off 51/50 by scheme — Merch's formulas).

## What a round does

1. **Round setup** — `roundNumber`, `numLots = 2 × numPlayers`, refill `promptPool` from the bank if it
   holds fewer than `numLots`, reset every per-round dict/list, secondScore ← **1000 coins** for everyone
   (`coins` dict reads default `startCoins`), `startClip`, 6-s "Round N" card.
2. **Artwork 1, Artwork 2** (Prepare → Paint → Finish, twice): *Prepare* (sequential `repeat`) pulls a
   prompt off `promptPool` per player, records `lotPrompts[i]` / `lotArtists[i]` (lot id `i = k·N + p`),
   and builds spaIndex-aligned `drawQuestions` ("ARTWORK 1 of 2 - paint: a dog wearing a monocle. Only
   you can see this title."), `drawDurations` (60 s, 1 s if disconnected), `drawActors`. *Paint*
   (`parallel smart`): private landscape `createDrawing`, capture on, all tools + 11 colours; svc writes
   `draw<k>Urls[playerId] = lastActionResult.url` (blank fallback) — one inlined
   `setCachedObjectFieldValue`, no scratch vars in the branches. Green "done" highlight + a 4-s private
   "Artwork saved!" card with the capture.
3. **Build lots** (`repeat numLots`): `lotIds = [0..2N−1]`, `lotUrls[i]` = the framed composite of
   artwork `i div N` by player `i mod N` (public-id surgery on the capture URL).
4. **Auction setup** — `lotOrder = shuffleList(lotIds)`; `orderedValues = sublist(shuffleList(valueBank), 0,
   numLots)` where `valueBank` = 100, 150, …, 900 (17 values ≥ 16 lots) so **every lot's value is unique
   within the round** and rank tips are never ambiguous; `halfLots = numPlayers`; 7-s "The auction begins"
   card.
5. **Auction loop** (`[]` nested loop over `loopIndex`, exits when `lotNo == numLots`):
   - **Prepare lot** (one emptyAction, ~90 svc entries): the lot's artist/title/url/value;
     `nonArtists`, `lotBidders = shuffleList(nonArtists)` (the shuffle is also the tie-break order);
     `tipTrueTo = lotBidders.0`, `tipFalseTo = lotBidders.1`; `bids = {}`, `highBid = 0`, `winner =
     lotArtist` (a safe id until a bid beats 0). Rank stats: `lotRank = 1 + |intersect(orderedValues,
     values above this one in valueBank)|`, `prevValue` (clamped index), `restMax = max(append(sublist
     after this lot, 0))` → booleans `isTop / isSecond / isBottom / beatsPrev / losesToPrev / beatsRest /
     inTopHalf`. `rankTrue` / `rankFalse` = the rank templates that are true (resp. applicable-and-false)
     now — chained `ifElse` appends, "the one before it" templates gated on `hasPrev`. Because exactly
     one of "top half" / "bottom half" is always true, both pools are always non-empty.
     **True tip**: kind ∈ {artist, value, rank} at random; artist template filled with the artist's name
     (or, for the "NOT by" template, a random non-artist who is not the recipient); value template filled
     with the real value; rank = `randomElement(rankTrue)`. **False tip**: artist template filled with a
     random non-artist who is not the recipient ("NOT by" → the real artist); value template filled with
     `value ± delta` (delta ∈ 50…300; direction forced up for `valueTipsUp`, down for `valueTipsDown`,
     coin-flip otherwise; clamped to 50…1000 so it can never equal the truth); rank =
     `randomElement(rankFalse)`. Templates are `formatString`s whose `format` is the runtime-chosen
     cached template.
   - **Prepare bids** (`repeat numPlayers`): spaIndex-aligned `bidQuestions` ("Lot 3 of 12: a dog wearing
     a monocle. You have 850 coins. TIP: This lot is by Alice - Your bid? Type 0 to pass."; non-recipients
     get "No inside information on this one, trust your eye."), `bidActors`, `bidDurations` (20 s / 1 s),
     `bidIsArtist`.
   - **Sealed bids** (`parallel smart numPlayers`, the Sketchophone "Type caption" / BLANK in 4 Words
     shape): per player a `createInput type:number`, private, vertical, `defaultValue −1`, `image` = the
     framed lot, the question above — skipped for the artist, who instead gets a 6-s "Your lot is on the
     block" card with the picture. svc: `bids[player] = selectElement(append(getObjectValues(
     lastActionResult), −1), 0)`.
   - **Tally bids** (`repeat |lotBidders|`): effective bid = `floor(min(max(raw, 0), coins))` (no answer /
     negative → 0; over-bids are clamped to what you have); the first strictly-higher bid in the shuffled
     order wins (`tbNewHigh` flag, then `winner` / `highBid` — the boolean-flag pattern).
   - **Resolve lot**: `sold = highBid > 0`; if sold: `coins[winner] −= highBid`, `coins[artist] +=
     highBid`, `artValue[winner] += lotValue`, one `updateScore` with two secondScore entries (winner,
     artist — always different players). 6-s reveal card to everyone with the picture: "SOLD to Bob for
     400 coins" / "No bids - lot withdrawn"; text "a dog wearing a monocle - by Alice. True value: 650
     coins. Bob paid 400 for it: +250." (sold / withdrawn sound); winner Lottie only on a profitable buy.
6. **Net worth** (`repeat`): `netWorth[p] = coins + artValue`, results lines → **Best net worth** →
   **Round winners** (all players at the max) → **Round results**: +1 to each, winner Lottie + clap, 15-s
   card "Alice wins the round!" listing every player's coins + art worth = net worth.
7. **Round end** caches `currentMinScore` → **End game?** (Emeralds host vote, `checkWinCondition`) →
   **Reset scores** → **End clip** → **Change players** (both spectator flags, empty).

Time at 6 players ≈ 120 s painting + 12 lots × (20 s bid + 6 s reveal + ~2 s) ≈ 8 min; at 8 players
≈ 10 min (16 lots).

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format
  hoisted (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours
  dropped; 5 learner cards + `tutorial:false`.
- Play-again: Emeralds vote with hoisted title/question/targets/options; `playAgain`/`reset` svc left
  literal (validator parity). PostGame: Emeralds winner notification (`fmtWinnerLine`, `winsWord`,
  `shareWinWord`) + `endClip`. `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` (main + coins
  secondScore, format `"($1) coins"`) in `beforeLoopActions`.
- 63 strings keys — every player-facing string, plus `bannerImg`/`wallpaperImg`, `drawColors`,
  `fmtLotUrl`, `blankCaptureUrl`, the economics data (`valueBank`, `kindChoices`, `dirChoices`,
  `deltaChoices`) and the seven content lists. `visualSettings` = cream `#FBF3E4` / plum `#3B1F2B` / gold
  `#C9A227`; zero per-action colours. Three working copies of tip sub-banks (`negArtistTips`,
  `upValueTips`, `downValueTips`) are seeded in the init block because the validator wants a `contains()`
  list arg cache-initialised.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via
  `allPlayers`, `setRole player`, score ← `currentMinScore`, both `showScore`s, `changeLayout`),
  `turnPlayerToSpectatorActions` (lists + layout), flags on the trailing empty group. Transitions only
  fire between rounds; `numLots`, coins and every per-round list are rebuilt for the new N at round setup.
- Layout: `HIGHLIGHT / VERTICAL / 50` on the first loop, no widget.

## Deviations / judgement calls / things I could not verify without a call

1. **Sealed bids, 20 s (brief said 15 s).** Simultaneous sealed `createInput type:number` instead of
   Bidiots' open outcry — one modal per lot, no turn order, no "going once… twice". 20 s because the tip
   is read inside the same prompt; `BID_SECONDS` in `gen_going_once.py`.
2. **The artist neither bids on nor gets a tip about their own lot.** Bidiots lets you buy your own
   painting (with a 50 % commission); here the artist receives 100 % of the price, so a self-bid would be
   a free lot — excluded instead. The artist sees a "Your lot is on the block" card while the others bid.
   Consequence: the bank's "do not let ($artist) buy their own lot back" tip is flavour only.
3. **Tips go to two different non-artists** (`lotBidders.0/.1`) — with 3 players both bidders get one.
   Nobody is told which kind they got; the tutorial and rules say "one true, one false". Tips are not
   shown separately (no extra modal) — they are the `TIP:` clause of the bid prompt.
4. **Values are a shuffled slice of 100…900 step 50**, unique per round (so "second most valuable" etc.
   are exact), not an independent random roll per lot. A false value tip is the truth ± 50…300, clamped
   to 50…1000 (a false "at least X" always quotes a higher X, a false "no more than X" a lower X).
5. **Round winner = highest net worth** (coins + true value of art owned), +1 to the main score; ties
   all score. Coins stay the secondScore all round (they do not switch to net worth at the end — the
   results card shows the breakdown). Withdrawn lots (no bids) belong to nobody and count for nothing.
6. **Bids over your coins are clamped to your coins**, decimals are floored, blanks / negatives are
   "no bid"; a 0 is a pass. No minimum increment, no opening bid. Ties → the shuffled bidder order.
7. **No loans, no screws, no house paintings, no "three title/value pairs on your phone"** (brief: skip
   loans; the rest was never asked for). Rounds via the play-again vote.
8. **Skip conditions inside the smart-parallel block** are per action (`selectElement(bidIsArtist,
   spaIndex)` and its negation) — the memory's "never a stage-level skip on a parallel block" rule; a
   per-action `skipCondition` that is a computed selector on a boolean list is unproven.
9. Inherited, still unverified in a call (Merch / Stitch Up / Ballpark / Old Money status files):
   `lastActionResult.url` shape `http(s)://res.cloudinary.com/liars-club/image/upload/v<10 digits>/
   drawings/<id>.png` (anything else 404s the framed lot); per-branch `setCachedObjectFieldValue` writes
   from a smart-parallel `createDrawing`; `createInput` `defaultValue −1` for non-submitters and the
   number arriving as a number (Royal Mafia, prod, does `maxValue`/`minValue` arithmetic on such bids —
   and `maxValue(createList(raw, 0))` coerces a string anyway); `image` on `createInput` (Sketchophone,
   prod, passes a capture URL the same way); `showScore` `format` from a cached strings key; `floor`;
   `indexOf` / `intersect` / `sublist` on number lists (`sublist` end-exclusive, as Merch's bracket
   assumes); `contains` / `randomElement` on strings-loaded string lists; `formatString` whose `format`
   param is a runtime-chosen cached template (same mechanism as a strings key); a `[]` loop holding a
   `repeat` group and a `parallel smart` group (Sketchophone's caption loop and Old Money's auction loop
   each do one of the two); Cloudinary first-render latency ~1–2 s per new composite.
10. **Prompt bank hygiene**: the generator rejects prompts containing `"`, `(` or `)` (formatString
    placeholder syntax) — none in the current bank; 150 prompts serve 9 full rounds at 8 players before a
    refill.
11. The pre-created staging copy carried Merch's name "(WIP)", banner and tags — replaced by the describe
    PATCH; its `testData` was left untouched.
12. No memory note written (the brief's deliverables are the files above).

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), round-start, auction-start, private "artwork saved" confirmations (Merch precedent), the artist's "your lot" card (replaces their bid modal), one reveal per lot (the payoff), one results card; bid feedback is the reveal itself.
- feedback_animatebox_empty_list → ✓ `winnerList` is always 1 id and only animates when sold; `roundWinners` always ≥ 1 (the max exists).
- feedback_showscore_usage → ✓ main + secondScore once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed; own prompts/tips (Ankit's bank), own art, own copy.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` in the welcome, `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip per round, endClip at round end and post-game.
- feedback_staging_upload_method → ✓ open API PATCH, round-trip verified.
- feedback_describe_required_fields / no_bold → ✓ five keys, "Going Once Overview", `3-8` both fields, `8 mins/round` = `timePerRound`, no `<b>`, `icon.png`, fixed section names, `dist` url.
- feedback_end_of_round_three_option_vote → ✓ Emeralds verbatim (hoisted labels).
- feedback_spectator_to_player_checklist → ✓ score, role, lists, both score displays, layout; no cards/one-off deals; coins are re-issued to `players` every round.
- feedback_parallel_block_patterns / feedback_parallel_precompute_pattern → ✓ per-player inputs precomputed into spaIndex-aligned lists (`drawActors`, `bidQuestions`, …); the only parallel writes are inlined `setCachedObjectFieldValue`s keyed by player id; no stage-level skip on the parallel groups.
- feedback_voteresult_shape → ✓ no `voteResult.0`; the input result is read through `getObjectValues` + `selectElement`.
- feedback_posthandlers_and_duration → ✓ no postHandlers (a non-submitter is a "no bid" via `defaultValue`); single-actor durations use the `allConnectedUsers` ifElse.
- feedback_cache_repeated_subexpressions / Boolean-flag pattern → ✓ validator-clean (0 warnings); `tbNewHigh` gates both `winner` and `highBid`.
- Eager-evaluation safety → ✓ every `ifElse` branch is valid unconditionally: clamped `prevIdx`, `restMax` with an appended 0, `winner` seeded with a real id, tip pools never empty at N ≥ 3.

## How to play-test it (Ankit)

1. ptr → New call → "Going Once" → 3+ players → Start. Expect the cream/gold welcome with the banner, the host's tutorial mixVote, 5 readable cards that do not replay next round, and every camera showing "1000 coins" as the small score.
2. Round 1: two private landscape whiteboards in a row, each titled "ARTWORK k of 2 - paint: <title>. Only you can see this title." (titles differ per player and per artwork); Submit → green box + "Artwork saved!" showing your capture. Then a 7-s "The auction begins" card naming 2×N lots.
3. Each lot: everyone except the artist gets "Place your bid" with the framed picture and a prompt "Lot k of M: <title>. You have X coins. TIP: … - Your bid? Type 0 to pass."; the artist gets "Your lot is on the block". Compare tips across players: exactly two players should have a real tip (one true, one false), the rest "No inside information…". Bid more than you have on one lot and confirm it is clamped; let one player time out (no bid).
4. Reveal: "SOLD to <name> for <bid> coins" with the picture, "<title> - by <artist>. True value: V coins. <buyer> paid B for it: ±N." — the buyer's coins drop by B, the artist's rise by B on the cameras; a lot where everyone typed 0 says "No bids - lot withdrawn". The true value must never repeat within a round, and rank tips ("second most valuable…") must agree with the revealed values afterwards.
5. After the last lot: the results card lists "name: coins + art worth = net worth" for everyone and the top net worth gets +1 on the main score with the Lottie + clap.
6. Host "Keep scores" → round 2 gets fresh titles (none repeated) and coins reset to 1000; "Reset scores" zeroes; "I'M SO DONE" ends with the winner/share-the-win banner. Have a spectator join between rounds and confirm they arrive on the lowest score, get 1000 coins and paint next round.
