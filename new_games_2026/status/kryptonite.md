# Kryptonite — build status (2026-09-20)

Retheme of Stick 'Em / Sticheln (Klaus Palesch). 3–6 players, 6 mins/round, tags `card game, strategic`.
Trick-taking with **no follow-suit**: the led colour is the weakest, every other colour is trump ranked by
number, ties to the earliest card, 0s only win an all-0 trick. Each round every player secretly plays one
card face-down into their video box — its colour is their **kryptonite**; at round end the weakness cards
flip and every captured card scores +1 unless it is in your kryptonite colour, in which case it costs its
number (the weakness card too). Built from My Favourite Things' trick loop (Braggart ordinal roles) +
Expired's face-down videobox decks + Braggart's per-player-count deck recreation.

## Where it is

| | |
|---|---|
| Staging setup | `e320659b-e6f9-4e7f-9b38-0450a2e2ef6d` on https://ptr.ludio.gg — name now **Kryptonite** (was "Kryptonite (WIP)", an MFT copy). Raw + describe PATCHed (both 200), re-GET byte-equal to local. |
| Deck | **`75be6ba7-5e17-4cf3-90d9-beecc390163e`**, `script.name` = `kryptonite_cards` — `GET /api/deck` had no row with that name, so it was POSTed once (201); read-back equals local. **Future updates must PATCH this id, never POST again.** |
| Game JSON | `game_jsons/kryptonite.json` — **0 errors / 0 warnings** (template `my_favourite_things.json` baseline: 0 / 0) |
| Cards | `game_jsons/kryptonite_cards.json` — 90 cards, 0 errors; sets `all`, `p3`, `p4`, `p5`, `p6` |
| Describe | `game_jsons/kryptonite_describe.json` — 0 / 0; url `dist_cards` (createDeck / createCustomDeck / createGenericCardWidget / dealDeck) |
| Generators | `scripts/kryptonite/gen_kryptonite_images.py` (Pillow art + Cloudinary, run with `/usr/bin/python3`; writes `kryptonite_images.json` + a contact sheet), `gen_kryptonite_cards.py`, `gen_kryptonite.py` (game JSON), `push_staging.py` (snapshot → deck POST/PATCH → raw → describe → re-GET diff; `--verify` for diff only; snapshots in `staging_snapshots/`) |
| Content bank | none needed (brief) |
| Assets | Cloudinary `images/zee_games/kryptonite/`: `banner.png` (1080², six crystal shards, no text), `wallpaper.png` (1600×900 pale mint with faint shard outlines), `cardback.png` (500×750 slate + green crystal), and 90 faces `<colour>_<n>.png` (500×750: colour frame, crystal shard, big number, colour name band, corner indices; 0s say "never wins a trick"). All version-less URLs, every upload sha1-verified against the live URL. Map in `scripts/kryptonite/kryptonite_images.json`. |

Play: `https://ptr.ludio.gg/?setup=e320659b-e6f9-4e7f-9b38-0450a2e2ef6d` (not opened by me — no live test, per brief).

## Deck subset per player count (Sticheln, stated as asked)

| players | numbers | colours | cards | per player |
|---|---|---|---|---|
| 3 | 0–8 | 5 (green, blue, red, purple, orange) | 45 | 15 |
| 4 | 0–11 | 5 | 60 | 15 |
| 5 | 0–14 | 5 | 75 | 15 |
| 6 | 0–14 | 6 (+ pink) | 90 | 15 |

Sets are `p3..p6` in the cards JSON; `createDeck` picks `formatString("p($1)", numPlayers)` (Braggart pattern) in
`beforeLoopActions` and is **re-run in both spectator transitions** so a roster change between rounds re-sizes the
deck. Card `weight` = colourIndex·15 + number so `dealDeck sortBy weight asc` groups hands by colour.

## What a round does (one gameLoop iteration)

1. **Round setup** — reset the per-round dicts, `startClip`, `shuffleDeck` + `dealDeck` 15 to everyone,
   `showAllPlayersHands`, widget on `trick_0..n-1` (dims `{3:[1,3],4:[1,4],5:[1,5],6:[2,3]}`), 8-s round card naming
   the leader.
2. **Pick kryptonite** — one smart-parallel branch per player: `playCards` (oneClick, **facedown**, 30 s / 1 s if
   disconnected, `playOneRandomCard`) into `videobox_<pid>`; the svc reads `suit`/`rank`/`label` with `getCardField`
   and records `painByPlayer`, `weakRankByPlayer`, `weakLabelByPlayer`; then a private 6-s "Your kryptonite is GREEN"
   card to that player only.
3. **14 tricks** (`[]` loop): Trick start (fresh widget), Show order (1st…6th fake roles), Label trick decks (player
   names), Play card loop (`playCards` any card, 25 s / 1 s, `playOneRandomCard`; after the lead the leader's deck is
   relabelled "Alice led BLUE" and later players' prompt says which colour was led), Evaluate winner (effective value =
   0 for a 0, number + 100 for a trump, number otherwise; strict `greaterThan` in play order from `bestValue = -1`),
   Bank trick (per `<winner>_<colour>` key: `cntBySuit` +1, `sumBySuit` + number), End trick (winner's deck →
   "Alice takes it!", `secondScore` = cards captured this round 🃏, clap + `animateBox`, **3-s pause** with the trick on
   the table, sweep to `won_<winnerIdx>`, winner leads).
4. **Reveal kryptonite** — parallel `flipOverTopCard` on every videobox deck.
5. **Score round** (repeat) — `safe = captured − painCount`, `score = safe − painSum − weaknessNumber`, `updateScore
   delta` per player, one results line each; **Round results** 15-s card listing every player's colour, weakness
   card and arithmetic.
6. **Play again vote** (Emeralds host vote, widget hidden) → Reset scores (if chosen) → **Collect kryptonite** (videobox
   → deck, repeat) → **End round** (secondScore → 0, `recallCards`, trick + won decks → deck, `removeWidget`,
   `endClip`, `roundIndex++`, `currentMinScore`; `checkWinCondition`) → **Change players** (both spectator flags;
   players / numPlayers / deck lists / leader rotate).

## Standard kit / hoisting

- Welcome notification with the host `formatString`; tutorial `createMixVote` in the validator-approved hoisted form
  (Expired / Ballpark / MFT), `"Everybody!"` literal in its svc; "Tutorial" group of 4 learner cards ending in
  `tutorial:false`.
- Play-again vote + postGame winner notification from Emeralds (hoisted targets/options; `I'M SO DONE` /
  `Reset scores` literals kept in svc). `winnersInfo.userIds = getPlayersWithMaxScore`. `showScore` ×2 in
  `beforeLoopActions` (second = "($1) 🃏").
- `strings.Default`: 38 keys — every header/text/question/label format, `bannerImg` / `wallpaperImg`, vote targets +
  options, `colourNames`. `visualSettings` mint palette `#eef7f0 / #12301c / #2fa84f` + `increaseHandHeight` + wood
  `cardHandBackgroundImage`; no per-action colours anywhere.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers/trickDecks/wonDecks,
  `setRole`, score ← `currentMinScore`, both `showScore`s, `createVideoboxDecks` rebuilt, `createDeck` re-sized,
  `changeLayout`); `turnPlayerToSpectatorActions` (`recallCards oldPlayer → deck`, lists, videobox decks, deck,
  `changeLayout`). Transitions fire only at the trailing group, i.e. between rounds, after End round has put every
  card back in the deck.

## Deviations from the brief / original, and things I could not verify without a call

1. **Secret kryptonite (per brief).** The original reveals pain cards simultaneously and pain colours are public; the
   brief says "playCards face-down to a videobox deck … revealed at round end", so the colour is **hidden all round**
   and only the owner is told. Deliberate consequence: the small score is the neutral **cards-captured count**, not
   a provisional round score, because a live score that dropped by 7 on a green 7 would leak the colour. If Ankit
   prefers the original's public pain colours, drop `facedown` on the pick `playCards` + `createVideoboxDecks` and
   change `kryptoText`/tutorial copy (one-line changes in `gen_kryptonite.py`).
2. **Simultaneous `playCards` in a smart-parallel block** with `facedown: true` into `videobox_<pid>` — An Apple a Day
   (prod) runs parallel `playCards`; Not My Problem (prod) plays face-down into a videobox deck; the combination is
   new. Per-branch temps (`kPlayer`, `kActor`, `kDuration`, `kTarget`, `kCard`, `kSuit`…) and concurrent writes to
   the shared `painByPlayer`/`weakRankByPlayer`/`weakLabelByPlayer` dicts follow MFT's `answers` dict (inherited
   assumption #1 from MFT). Symptom if the engine races: a player's results line shows the wrong colour/card.
3. **`getCardField(cardId, "suit" | "rank" | "label")`** inside the `playCards` svc — only `"name"` is proven in the
   repo (Topaz 25 / MFT); `suit`/`rank`/`label` are standard card fields so this should be fine.
4. **Deck re-creation in the spectator transitions** (`createDeck` again with the new `p<N>` set, same local name) is
   Braggart's prod pattern; here it additionally relies on End round having recalled every card first (it always
   runs before the trailing group).
5. **`emptyAction` with `preset.delay: 3`** to leave the finished trick on the table — An Apple a Day (prod) uses
   `delay` on `emptyAction`. There is no per-trick reveal notification (cards are face-up, the winner is animated and
   labelled), per the "sound + animateBox over notifications" rule.
6. **`moveCards` from a cached deck LIST (`trickDecks`, `wonDecks`) to a cached / preset single deck** — MFT moves
   `trickDecks → discard`; the `to: wonDeck` cached target is the same shape.
7. **Negative scores.** Sticheln totals go negative and `updateScore delta` is sent negative numbers; whether the
   camera score display renders negatives cleanly is unverified.
8. **`flipOverTopCard` on videobox decks** (Expired) and **`moveCards videobox → deck` with `facedown`** (Expired) are
   inherited, unverified Expired assumptions; `createVideoboxDecks facedown` is documented.
9. **`formatString` with 8 args** (`resultLine`) — Expired used 7.
10. **`incObjectFieldValue` with a computed single-key `ids` list** and **`setCachedObjectFieldValue` with a computed
    `add(...)` value** — MFT/Hungarian Mafia shapes, new combination.
11. **Hands after 14 tricks should be empty**; `recallCards` at End round is a safety net only. The trick loop ends on
    `playerHand(players.0)` being empty (MFT/Braggart).
12. **Deck labels** may truncate ("Alice led PURPLE", "Alice takes it!") on the 2×3 six-player grid.
13. `testData` on the staging setup (6 test players, from the MFT copy) was left untouched.
14. Inherited from MFT: dotted cached refs into lists, the Emeralds `winner` engine var, the transparent
    `setImagesRow 230` + `increaseHandHeight`, the validator's counted-rows fix.

## Procedural notes

- No content bank (brief). Card art is 93 uploads; new public_ids served the exact bytes immediately (sha1 match on
  all 93). Re-renders stamp a `rendered` tEXt chunk so a re-upload + `invalidate=true` purges the edge.
- The shared scratchpad is used by sibling builds — scratch files got overwritten mid-session; prefix scratch files
  with the slug.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), 8-s round card, one private kryptonite card per
  player, one 15-s results card per round, winner. No per-trick card.
- feedback_animatebox_empty_list → ✓ `animateBox` always has exactly one winner (`bestValue` starts at −1, every
  effective value is ≥ 0, so the first card always sets `winPlayer`).
- feedback_showscore_usage → ✓ once (+ secondScore) in beforeLoop; re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ `playable: availableCards`, no include/exclude — every card is legal by
  design (no follow rule).
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors / feedback_game_naming → N-A single team / ✓ own name, copy and art; no publisher text
  or card names reproduced.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in End round.
- feedback_card_game_required_setup → ✓ trick decks `public`, `changeLayout HIGHLIGHT/VERTICAL 45`, `setImagesRow`
  transparent 230 + `increaseHandHeight`, `showAllPlayersHands` after the deal.
- feedback_card_widget_defaults → ✓ wood texture on widget and hand.
- feedback_getcardfield_vs_getobjectfield → ✓ `getCardField` only in the two `playCards` svcs; dicts elsewhere.
- feedback_posthandlers_and_duration → ✓ `playOneRandomCard` on both timed `playCards`; `allConnectedUsers` duration
  on every single-actor action; host vote 120 s (Emeralds verbatim).
- feedback_trick_taking_design / feedback_secondscore_trick_taking → ✓ two-score model, 🃏 captured cards reset
  unconditionally at End round, clap to all players.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score, role, lists, videobox decks, deck size, layout; no one-off cards
  (hands are per round).
- feedback_no_parallel_for_action_loops → ✓ bare `[]` trick loop with `isActionLoop` in the last group.
- feedback_parallel_block_patterns → ✓ smart blocks only (no dependent votes); per-branch keys prefixed `k`/`r`.
- feedback_voteresult_shape → ✓ no `voteResult.0` scalar reads outside the verbatim kit.
- feedback_card_json_required_fields / feedback_card_sets_format → ✓ validator-clean, unique names, sets are
  `{name: 1}` dicts.
- feedback_widget_hide_around_votes → ✓ remove/restore around the play-again vote.
- feedback_create_deck_and_roles → ✓ `createDeck.name` = `kryptonite_cards` = cards `script.name`; roles list present.
- describe: five keys, "Kryptonite Overview", `3-6` both fields, `6 mins/round` = `timePerRound`, fixed section
  names, `icon.png`, no `<b>`, square banner without text, tags from the prod set → ✓.
- staging: deck POST (id above) + raw + describe PATCH, re-GET matches → ✓.

## How to play-test it (Ankit)

1. ptr → New call → "Kryptonite" → 3+ players → Start. Expect the mint welcome with the crystal banner, the host's
   tutorial mixVote, then "Round 1: choose your kryptonite" and a 15-card hand sorted by colour (3p: only 0–8 in five
   colours; 6p: pink appears and numbers go to 14).
2. Each player plays one card: it should land face-down in their own video box (cardback showing), and only that
   player should get the "Your kryptonite is GREEN / You played Green 7" card. Let one player time out (30 s) to
   confirm a random card is chosen.
3. Trick 1: the leader is highlighted with the "you lead" prompt and 1st…Nth roles show on cameras; after the lead the
   leader's pile reads "Name led BLUE" and later prompts say "BLUE was led". Play a mix of colours and check the
   winner: highest non-led colour wins; all-led-colour → highest of it; ties → earlier card; a 0 must never win
   unless everything is 0.
4. On the win: winner's pile reads "Name takes it!", clap + animation, 3-s pause, cards vanish, 🃏 count on the winner's
   camera goes up by the player count, winner leads next.
5. After 14 tricks: every video-box card flips face-up, then the results card shows each player's colour, weakness
   card and "+safe −painSum −weakness = total" line; the big scores must move by exactly those totals (negatives
   included).
6. Host vote (widget hidden): "Keep scores" → round 2 with the lead rotated one seat and 🃏 back to 0; "Reset scores"
   zeroes; "I'M SO DONE" → winner / share-the-win banner. Between rounds have a spectator join: they should arrive on
   the lowest score and be dealt in next round with the deck re-sized (a 4th player turns 0–8 into 0–11).
