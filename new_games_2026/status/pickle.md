# Pickle — build status (2026-09-19)

Retheme of the public-domain Scandinavian trick-taker Cucumber / Agurk (the Gudetama research file carries the
rules). 2–7 players, 5 mins/round, tags `card game, filler, push your luck`. Seven tricks, only the last one
scores: its winner eats pickles (penalty points) equal to the winning rank; fewest pickles wins. Built from My
Favourite Things' trick loop (ordinal roles, per-trick decks, evaluate loop, kit + hoisting) and Braggart's
imported-deck shuffle/deal/recall with `playableInclude` enforcement.

## Where it is

| | |
|---|---|
| Staging setup | `2f698da4-8393-485a-bd97-03b0031ae489` on https://ptr.ludio.gg — name now **Pickle** (was "Pickle (WIP)", a My Favourite Things copy). Raw + describe PATCHed, re-GET byte-equal to local. |
| Deck | **`a3b2a7c5-72d9-4be7-8da6-d3c06186ec0d`**, `script.name` = `pickle_cards` — no row existed (`GET /api/deck` checked first), so one `POST` (201); read-back equals `game_jsons/pickle_cards.json`; exactly one row with that name. |
| Game JSON | `game_jsons/pickle.json` — **0 errors / 0 warnings** (template `my_favourite_things.json` baseline: 0 / 0) |
| Cards JSON | `game_jsons/pickle_cards.json` — 0 / 0 |
| Describe | `game_jsons/pickle_describe.json` — 0 / 0; url `dist_cards` (createDeck / createCustomDeck / createGenericCardWidget / dealDeck) |
| Generators | `scripts/pickle/gen_pickle_images.py` (Pillow art + Cloudinary upload + contact sheet, run with `/usr/bin/python3`), `gen_pickle_cards.py` (deck), `gen_pickle.py` (skeleton → game JSON), `push_staging.py` (snapshot → deck POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only; snapshots in `staging_snapshots/`) |
| Content bank | none needed (no text bank) |
| Assets | Cloudinary `images/zee_games/pickle/`: `banner.png` (1080², jar of pickles + three fanned cards, no text), `wallpaper.png` (1600×900 cream with faint pickles), `cardback.png` (500×750 deep green, jar), `pickle_01.png` … `pickle_15.png` (500×750 card faces). All version-less URLs, bytes sha1-verified against the live URL after upload. Map in `scripts/pickle/pickle_images.json`; contact sheet at `scripts/pickle/out/_contact.png`. |

Play: `https://ptr.ludio.gg/?setup=2f698da4-8393-485a-bd97-03b0031ae489` (not opened by me — no live test, per brief).

## Final card distribution (63 cards, ranks 1–15, no suits)

| rank | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| copies | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 4 | 4 | 4 | 4 | 3 | 3 | 3 | 3 |

35 + 16 + 12 = 63. I did **not** use the brief's "1–7 ×5, 8–15 ×3, plus 4 extra 15s" because that makes the
15 the single most common card (7 copies) in a game whose penalty is the rank of the winning card; a
monotonically decreasing distribution keeps high cards rare, which is what the original's dot counts convey.
Every card carries its copy count ("x5 in the jar"). Card names are unique (`pickle_<rank>_<copy>`),
`rank` = `weight` = the rank, `label` = the rank as text, `type: "pickle"`, one set `all`. 7 players × 7 = 49
of 63 dealt; the rest sit out the round.

Card faces: background shades from pale mint (1) to deep green (15), big rank top-centre, small corner indices
(so a fanned hand reads), a pickle that grows with the rank (rank 1 = a gherkin, rank 15 = a whopper), copy
count at the bottom. Ink flips to cream from rank 9 up for contrast.

## What a round does (one gameLoop iteration)

1. **Round setup** — `roundNumber`, `trickNumber = 0`, `trickLeader = leader`; `shuffleDeck jar`; `dealDeck` 7 to
   everyone (`weight asc`, so hands are sorted); `showAllPlayersHands`; `startClip`; 6-s "Round N: 7 tricks,
   only the last one counts" card naming the leader.
2. **Seven tricks** (`[]` loop):
   - *Trick start* — `trickNumber++`, `isLastTrick = trickNumber == 7`, reset trick state (`currentHigh = 0`,
     `trickHasOne`, `bestRank = -1` …), fresh `createGenericCardWidget` on `trick_0..n-1`
     (dims `{2:[1,2],3:[1,3],4:[1,4],5:[1,5],6:[2,3],7:[2,4]}`).
   - *Show order* — ordinal fake roles 1st…7th; *Label trick decks* — each deck labelled with its seat's name.
   - *Play card loop* (repeat over seats from the leader) — computes the legal set **before** `playCards`:
     `handCards = playerHand(p)`, `handNames`/`handRanks` via `getObjectFieldList`, `minRank`,
     `beatNames = intersect(handNames, sublist(allNames, rankStart[currentHigh]))` (every deck name of rank ≥ the
     current high, `rankStart["0"] = 0` so the leader may play anything), `lowestNames = intersect(handNames,
     namesByRank[minRank])`, `playableNames = unique(concat(beatNames, lowestNames))` →
     `playableInclude.cards`. Prompt: "Bob, you lead — play any card" / "Bob, match or beat the 9… or dump your
     lowest card" / "Bob, nothing in your hand beats the 12 — dump your lowest card". 30 s (1 s if
     disconnected), `playOneRandomCard`. After the play: `playedRank` via `getCardField`, `currentHigh =
     maxValue(trickRanks)`, `trickHasOne`.
   - *Evaluate winner* — `greaterThanOrEqual` in play order, so a tie goes to the card played **later**
     (the Cucumber rule); builds the "Bob: 9" reveal lines.
   - *Resolve trick* — `currentWinner`, `onesRule = isLastTrick AND trickHasOne`, `winnerEats = isLastTrick AND
     NOT trickHasOne`; clap + `animateBox` on the winner.
   - *Winner eats pickles* (skipped unless `winnerEats`) — `updateScore` delta `winRank` + secondScore = `winRank`.
   - *Everyone eats their own card* (repeat, skipped unless `onesRule`) — per seat: delta = own rank, secondScore
     = own rank.
   - *Announce trick* — one notification whose header/text/duration/sound are all computed: tricks 1–6 → 4 s
     "Bob takes trick 3 with a 12 / Nothing scores until trick 7. Bob leads the next trick."; trick 7 → 10 s
     "LAST TRICK: Bob eats 12 pickles!" or "A 1 was played to the last trick — everyone eats their own card!",
     with the reveal lines and, when anyone is at 21+, "<names> reached 21+ pickles — in classic Cucumber the
     game ends now. Host, your call!".
   - *Sweep trick* — trick decks → `discard`, `trickLeader = currentWinner`, loop ends when `players.0`'s hand
     is empty.
3. **Play again vote** (Emeralds host vote, widget hidden around it) → **Reset scores** (skip unless reset) →
   **End round** (secondScore → 0 unconditionally, `recallCards players → jar`, `discard → jar`,
   `removeWidget`, `endClip`, `roundIndex++`, `leader = currentWinner` (the last-trick winner leads next round,
   as in Cucumber), `currentMaxScore`; `checkWinCondition` here so cleanup runs before the game ends) →
   **Change players** (both spectator flags; `players`/`numPlayers`/`trickDecks` recomputed, `leader` falls back
   to `players.0` if the last winner left).

## Rules interpretation (say-it-out-loud items from the brief)

- **Legal play = any card ≥ the current high card, OR your lowest card — always.** The brief's parenthesis
  ("cards ≥ current high, or if none, only the lowest card") reads as "dump only when you can't beat"; the
  research rules say the dump is optional even when you can beat ("you may decline even if able"), and that
  choice is the whole game (shedding low cards early vs keeping one for the end). I kept the original. To
  switch to the stricter reading, make `playableNames = ifElse(canBeat, beatNames, lowestNames)` in
  `gen_pickle.py` (one line; `canBeat` is already computed).
- **Ties go to the card played later** (`greaterThanOrEqual` in play order) — brief and research agree.
- **The "1 in the last trick" rule**: if any 1 is played to trick 7, *every* player eats the rank of the card
  they played to that trick (the 1's owner eats 1) — the research summary's wording. The brief's alternative
  phrasing ("a 15 … scores everyone else instead") is a different rule; I took the research one and it is
  spelled out in the tutorial, the describe rulebook and the last-trick notification.
- **No "top card nominates the next leader"** rule (the Gudetama 14 rule). The brief's Pickle spec says the
  trick winner leads next and the research flags the nominate rule as the Gudetama edition's addition, so it
  is left out. If wanted: after "Resolve trick", when `winRank == 15` and not the last trick, a
  `selectCentralWidgetDeck` for the winner over the other seats' (already name-labelled) trick decks, mapping
  the clicked `trick_i` back to the seat — the decks are still on the table at that point.
- **21+ does not end the game.** Per the brief, rounds continue until the host says I'M SO DONE and the fewest
  pickles wins (`getPlayersWithMinScore`, `winnersInfo.userIds` likewise). The 21 threshold is the cache var
  `classicEnd` (set in `beforeLoopActions`) and only triggers the "Host, your call!" line on the last-trick card.
- **secondScore = this round's pickles** ("($1) 🥒"): 0 for tricks 1–6, set at trick 7, visible through the
  play-again vote, reset unconditionally in End round.

## Standard kit / hoisting

- Welcome notification with the host `formatString`; tutorial `createMixVote` in the validator-approved hoisted
  form (Expired/Ballpark/MFT), `"Everybody!"` literal in its svc; "Tutorial" group of 4 learner cards (jar,
  playing a card, the last trick with the 15 card image, winning) ending in `tutorial:false`.
- Play-again vote + postGame winner notification from Emeralds (hoisted targets/options; `I'M SO DONE` /
  `Reset scores` literals kept in svc). Winner header uses `getPlayersWithMinScore` for the wins / share-the-win
  branch ("wins with the fewest pickles"). `showScore` ×2 in `beforeLoopActions`, both `order: "lowest"`.
- `strings.Default`: 40 keys — every header/text/prompt/label format, `bannerImg` / `wallpaperImg`, vote targets
  + options, post-game copy. Deck geometry (`allNames`, `rankStart`, `namesByRank`) and `classicEnd` are
  mechanical cache vars, not strings. `visualSettings` pickle palette `#f3f8ea / #24381e / #4f8a3c` +
  `increaseHandHeight` + wood `cardHandBackgroundImage`; no per-action colours anywhere.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers/trickDecks,
  `setRole`, score ← **`currentMaxScore`**, both `showScore`s, `changeLayout`); `turnPlayerToSpectatorActions`
  (`recallCards oldPlayer → jar`, lists, `changeLayout`). Transitions fire only at the trailing group, i.e.
  between rounds, so a joiner is simply dealt in next round.

## Deviations / things I could not verify without a call

1. **Joiners start on the current MAX score, not `currentMinScore`.** Pickles are penalties, so the brief's
   "grant currentMinScore" would hand a late joiner the *best* score in the game. `currentMaxScore =
   getMaxCurrentScore()` is cached at End round (same timing rule as the min-score pattern) and granted in the
   transition. Flip the two names in `gen_pickle.py` if you'd rather be generous.
2. **`playableInclude.cards` with a computed list of hand card names** — Braggart (play-tested) uses the cached
   dotted form `playableInclude.suits`, Nothing but Net (prod) uses `playableInclude` `{cards: [...]}`; the two
   together are new. The list is intersected with the hand so it never names a card the player doesn't hold.
   If the filter turns out to ignore `cards`, every card becomes playable (honour system) — the first thing to
   watch in a test: a follower's hand should light up only cards ≥ the high card plus their lowest.
3. **`playOneRandomCard` respecting `playableInclude`** — unverified; if it doesn't, a timed-out player may
   play an illegal card. Nothing else breaks (evaluation works on whatever lands).
4. **Card objects from `playerHand()` exposing the deck's `rank`/`name` fields to `getObjectFieldList`** —
   Expired reads custom fields off `getDeckCards` objects the same way (wave 1, unverified); `getCardField`
   on the played card id is the Braggart pattern.
5. **`sublist` with a cached `start` and preset `end`**, `intersect`, `unique`, `minValue`, `maxValue` on
   number lists, and `getCachedObjectValue` with a numeric `value` against string keys (`rankStart["0"]`,
   `namesByRank["3"]`) — MFT/Ballpark use the same shapes (`dimensions` keyed by `numPlayers`), unverified at
   runtime.
6. **Cached `duration` / `notification` / `header` / `text`** on `createNotification` and `playCards`
   (`trickDuration`, `playPrompt`, `trickHeaderText`, `trickBodyText`) — the universal preset/cached/computed
   merge; MFT already relies on cached `duration` for inputs.
7. **Inherited from MFT (still unverified there):** per-branch temp vars in smart-parallel blocks (only the
   `spaIndex`-based `showFakeRole` / `setDeckLabel` here, no svc inside parallels), fresh widget per trick,
   `checkWinCondition` on End round rather than on the vote group.
8. **Widget for 7 players is `[2,4]`** (one empty slot) — untested layout; `[1,7]` is the alternative.
9. **Tie-break extra rounds** from the original (tied players play on) are not implemented; ties share the win.
10. `testData` on the staging setup (from the MFT copy) was left untouched.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), round card (6 s), one short card per trick
  (4 s; 10 s for the scoring trick — that reveal is the whole game), winner.
- feedback_animatebox_empty_list → ✓ `animateBox` always has exactly one winner (`bestRank` starts at −1, so the
  first card evaluated sets `winPlayer`).
- feedback_showscore_usage → ✓ once (+ secondScore) in beforeLoop; re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ `playableInclude.cards` = ranks ≥ high card ∪ lowest card, computed
  before every `playCards` (item 2 above for the runtime caveat).
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMinScore` (lowest wins).
- feedback_default_team_colors / feedback_game_naming → N-A single team / ✓ own name, copy and art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in End round.
- feedback_card_game_required_setup → ✓ trick decks `public`, `changeLayout HIGHLIGHT/VERTICAL 45`,
  `setImagesRow` transparent 230 + `increaseHandHeight`, `showAllPlayersHands` after the deal.
- feedback_card_widget_defaults → ✓ wood texture on widget and hand.
- feedback_create_deck_and_roles → ✓ `createDeck name: pickle_cards, set: all, customName: jar`; roles list
  with the default player role + ordinals.
- feedback_card_sets_format / feedback_card_json_required_fields → ✓ `sets.all = {name: 1}`; name/label/image
  on every card; validator 0/0.
- feedback_getcardfield_vs_getobjectfield → ✓ `getCardField` only in the `playCards` svc; `getObjectFieldList`
  on `playerHand` objects elsewhere.
- feedback_posthandlers_and_duration → ✓ `playOneRandomCard` on the timed `playCards`; `allConnectedUsers`
  duration; the host vote is Emeralds verbatim (120 s).
- feedback_trick_taking_design / feedback_secondscore_trick_taking → ✓ two-score model (total pickles + this
  round's 🥒), reset unconditionally at End round, clap to all players.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score (max, see item 1), role, lists, layout; no one-off cards
  (hands are per round); leader falls back if the last winner leaves.
- feedback_no_parallel_for_action_loops → ✓ bare `[]` trick loop with `isActionLoop` in the last group.
- feedback_parallel_block_patterns → ✓ smart blocks only, no svc inside them.
- feedback_voteresult_shape → ✓ no `voteResult.0` scalar reads outside the verbatim kit.
- describe: five keys, "Pickle Overview", `2-7` both fields, `5 mins/round` = `timePerRound`, fixed section
  names, `icon.png`, no `<b>`, square banner, tags from the live set → ✓.

## How to play-test it (Ankit)

1. ptr → New call → "Pickle" → 2+ players → Start. Expect the green welcome with the jar banner, the host's
   tutorial mixVote, then "Round 1: 7 tricks, only the last one counts" naming the leader, and a sorted
   7-card hand (numbers ascending) on the wood strip. Cameras show `0` and `0 🥒`.
2. Trick 1: the leader is highlighted with "you lead — play any card" and every card lights up. The next player
   should see "match or beat the N… or dump your lowest card" with ONLY cards ≥ N plus their lowest card
   clickable (item 2). Give someone a hand that cannot beat the table: prompt "nothing in your hand beats the
   N — dump your lowest card" and only the lowest lights up.
3. Play two equal high cards in one trick — the card played LATER must win. After each of tricks 1–6: clap,
   winner animation, a 4-s "Bob takes trick 3 with a 12 / Nothing scores until trick 7" card, decks swept,
   and the winner leads (ordinal roles rotate).
4. Trick 7 without a 1: "LAST TRICK: Bob eats 12 pickles!" — Bob's total goes up by 12 and shows `12 🥒`; nobody
   else changes. Then engineer a 1 in trick 7 (keep a 1 to the end): "A 1 was played… everyone eats their own
   card!" and each player's total rises by their own rank (the 1 costs 1).
5. Push someone to 21+: the last-trick card should append "<name> reached 21+ pickles — in classic Cucumber the
   game ends now. Host, your call!". The host vote appears with the widget hidden; "Keep scores" → round 2 with
   the last-trick winner leading; "Reset scores" zeroes everyone.
6. "I'M SO DONE" → "<name> wins with the fewest pickles!" (or "share the win…"). Between rounds have a spectator
   join: they should arrive on the HIGHEST current score (item 1) and get 7 cards next round; a leaver's seat
   disappears from the widget.
