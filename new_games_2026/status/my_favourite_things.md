# My Favourite Things — build status (2026-09-19)

Trick-taking party game (retheme-free: the original ships only a component set, all copy here is ours).
3–6 players, 6 mins/round, tags `card game, icebreaker, strategic`. Each player types their top 5
favourites in a category plus one thing they hate; the six answers become text cards dealt to a
neighbour, who plays them in six tricks without knowing the ranks. Lowest rank wins; the broken heart
beats a #1 only. Built from Braggart's trick loop + Wisecrack's per-player `createInput` block.

## Where it is

| | |
|---|---|
| Staging setup | `b55c3161-bd83-4a91-9859-955a5bc9edb7` on https://ptr.ludio.gg — name now **My Favourite Things** (was "… (WIP)", a Braggart copy). Raw + describe PATCHed, re-GET byte-equal to local. |
| Deck | **none** — every card is a runtime `createCard` text card (Handshake/Wisecrack/Climb the Ladder precedent), so there is no `_cards.json` and no `/api/deck` row. |
| Game JSON | `game_jsons/my_favourite_things.json` — **0 errors / 0 warnings** (template `braggart.json` baseline: 0 / 3, now 0 / 2 — see validator note) |
| Describe | `game_jsons/my_favourite_things_describe.json` — 0 / 0; url `dist_cards` (createCard / createCustomDeck / createGenericCardWidget / dealDeck) |
| Generators | `scripts/my_favourite_things/gen_mft_images.py` (Pillow art + Cloudinary, run with `/usr/bin/python3`), `gen_mft.py` (bank + skeleton → game JSON), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET diff; `--verify` for diff only; snapshots in `staging_snapshots/`) |
| Content bank | `new_games_2026/content/my_favourite_things.json` — all 150 `{category, hint}` items loaded into `strings.Default.categoryBank` |
| Assets | Cloudinary `images/zee_games/my_favourite_things/`: `banner.png` (1080², card fan + heart / broken heart, no text), `wallpaper.png` (1600×900 cream with faint hearts), `cardback.png` (500×750). Version-less URLs, bytes sha1-verified against the live URL. Map in `scripts/my_favourite_things/mft_images.json`. |

Play: `https://ptr.ludio.gg/?setup=b55c3161-bd83-4a91-9859-955a5bc9edb7` (not opened by me — no live test, per brief).

## What a round does (one gameLoop iteration)

1. **Round setup** — takes `numPlayers` categories off a shuffled working copy of the bank (`catDeck`/`catPtr`,
   reshuffled when it runs low; the strings bank is never written), builds `categoryByPlayer` / `hintByPlayer`,
   picks the pass direction (**left on odd rounds, right on even** — the original's round-2 rule; `passOffset`
   = 1 or `numPlayers-1`), clears the per-round dicts, `startClip`, 6-s "Round N: write your favourites!" card.
2. **Write favourites** — one **smart-parallel branch per player** (Wisecrack pattern): six private
   `createInput`s in a row (35 s each, 1 s if disconnected), question = "PIZZA TOPPINGS - the ones you'd
   actually order. Your #1 FAVOURITE: the one you love most." … "#5 favourite?" … "Now the BROKEN HEART:
   one you cannot stand." Each answer lands in the shared `answers` dict under `<pid>_<rank>`; blank/timeout →
   "(left blank)". Then a private "Got it! Your six answers are on their way to Bob" card.
3. **Build hands** (repeat over authors) — six `createCard`s per author into `pool_<recipientIdx>`
   (pastel background per author, `fontHeightPercentage 9`, **no `ratio`**, `enlargeOnHover`), created in a
   **random slot order** so neither the pool order, the `weight` (= creation order) nor the card `name`
   (`r<round>_a<author>_c<creation>`) says anything about rank. Ranks / authors / texts live only in cache
   dicts keyed by card name (`rankByCard`, `authorByCard`, `textByCard`); `heldCategory[recipient]` is the
   category of the hand they hold. `dealDeck` 6 cards to the recipient (`sortBy weight asc`).
4. **Show hands** — `showAllPlayersHands` + a 20-s read-out card listing every hand ("**Bob** plays **Alice**'s
   PIZZA TOPPINGS: ham, pineapple, …", items shuffled) — the original's "read your six items aloud" step.
5. **Six tricks** (`[]` loop, Braggart structure): Trick start (fresh `createGenericCardWidget` on the
   `trick_0..n-1` decks, dims `{3:[1,3],4:[1,4],5:[1,5],6:[2,3]}`), Show order (ordinal fake roles 1st…6th),
   Label trick decks ("Alice: PIZZA TOPPINGS"), Play card loop (`playCards`, any card, 30 s / 1 s,
   `playOneRandomCard`; rank looked up from `rankByCard` via `getCardField(...,"name")`), Evaluate winner
   (lowest **effective** rank wins: broken heart = 0 when a #1 is on the table, 6 otherwise; strict `lessThan`
   in play order so ties go to the earlier card), **Reveal ranks** (deck labels become "Alice: #1 favourite",
   "Bob: BROKEN HEART" …), End trick: +1 to the winner (**+3** when the winning card was a #1 = 1 + 2 bonus),
   **+1 to the author** of a winning broken heart, `secondScore` = tricks this round (❤️), clap + `animateBox`,
   a 7-s reveal card listing every card with its rank and the bonus line, trick → `discard`, winner leads.
6. **Play again vote** (Emeralds host vote, widget hidden around it) → **Reset scores** (skip unless reset) →
   **End round** (secondScore → 0, recall + sweep to `discard`, `removeWidget`, `endClip`, `roundIndex++`,
   `currentMinScore`; `checkWinCondition` here so cleanup runs before the game ends) → **Change players**
   (both spectator flags; players / numPlayers / trickDecks / leader rotate).

## Standard kit / hoisting

- Welcome notification with the host `formatString`; tutorial `createMixVote` in the validator-approved hoisted
  form (Expired/Ballpark), `"Everybody!"` literal in its svc; "Tutorial" group of 4 learner cards ending in
  `tutorial:false`.
- Play-again vote + postGame winner notification from Emeralds (hoisted targets/options; `I'M SO DONE` /
  `Reset scores` literals kept in svc). `winnersInfo.userIds = getPlayersWithMaxScore`. `showScore` ×2 in
  `beforeLoopActions` (second = "($1) ❤️").
- `strings.Default`: 53 keys — every header/text/question/label format, `bannerImg` / `wallpaperImg`, vote
  targets + options, `rankLabels`, `categoryBank`. `visualSettings` rose palette `#fff2f5 / #3a1e2c / #e25470`
  + `increaseHandHeight` + wood `cardHandBackgroundImage`; no per-action colours anywhere.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers/trickDecks,
  `setRole`, score ← `currentMinScore`, both `showScore`s, `changeLayout`); `turnPlayerToSpectatorActions`
  (`recallCards oldPlayer → discard`, lists, `changeLayout`). Transitions fire only at the trailing group, i.e.
  between rounds, so a joiner simply gets a category next round and a leaver's cards are swept.

## The rank-visibility question (from the brief)

`createCard` does persist `rank`/`weight`/`suit`/`label`/`description` on the card object (Card Actions doc),
and `label` is what the engine's "You played $(cards)" line prints. I could not prove from the docs that the
hand UI never surfaces those fields (e.g. a sort or tooltip), so **the rank is not on the card at all**: cards
carry only `name`, `label`/`text` (= the answer), `type: "mft"` and a `weight` equal to a random creation order.
Rank, author and text are resolved from cache dicts keyed by the card name, and the name itself is
`r<round>_a<authorIdx>_c<creationIdx>` (creation index is random w.r.t. rank). Even a full dump of the card
object reveals nothing about the ranking.

## Deviations / things I could not verify without a call

1. **Per-branch temp vars inside a smart-parallel block** (`wPlayer`, `wActor`, `wDuration`, `wCategory`,
   `wHint`, `wRecipient` in "Write favourites"). This follows Sketchophone's "Make drawing" and Categorical's
   "Submit words" (both prod), which save `spaIndex`-derived vars in a leading `emptyAction` and read them in the
   branch's later actions; the `answers` dict is mutated from all branches exactly like Wisecrack's
   `playerToFirstAnswer`. If the engine ever races here the symptom would be two players getting the same
   category prompt — the first thing to check in a 3+ player test.
2. **`createCard` text wrapping / legibility** — `fontHeightPercentage 9` on the default 0.625 ratio (per the
   spec: no `ratio`). Climb the Ladder renders whole sentences at 10 %, so wrapping is assumed; if long answers
   look cramped, drop to 8 or add `ratio` in `make_card()`.
3. **Emojis in answers** — `createCard` does not support emojis; a player who types one may get a blank glyph on
   the card. No filter is applied (`createInput` has none for emoji).
4. **`createCard` with `cached` `name`/`label`/`cardText` from dotted list refs** (`dealTexts.0`, `cardNames.0`)
   — dotted cached refs are standard (`players.0`), and cops_and_robbers passes a computed `name`; the exact
   combination is new. `getCardField(playedCardId, "name")` is used by Topaz 25 / Carte Royal Mafia.
5. **`setCachedObjectFieldsValues`** with a cached names list + cached values list — used by the trivia nights and
   Hungarian Mafia with the same param shapes.
6. **`sublist` with cached `start` and `end`** (`catPtr`/`catEnd`) — Ballpark used a cached end only.
7. **Deck labels** are "Name: CATEGORY" at trick start and "Name: #2" / "Name: BROKEN HEART" after the reveal;
   long category names may truncate in the label. The reveal notification carries the same info in full.
8. **Read-out card** is one 20-s notification for up to six lines; on a 6-player table it is a lot of text.
   Alternative if it reads badly: one card per hand (repeat over players).
9. **Round-end**: no round summary card — scores are on the cameras and every trick already had a reveal card.
   `checkWinCondition` sits on "End round" (after `endClip`/`removeWidget`), not on the vote group as in Braggart,
   so cleanup runs when the host picks I'M SO DONE.
10. **Validator change**: `documentation/validate_game_json.py::_check_increase_hand_height_pair` counted only
    non-transparent image rows when deciding whether the hand strip is "tall enough", so every dealDeck game with
    the standard transparent `setImagesRow maxHeight 230` (Braggart, Emperor) got a false "add a setImagesRow"
    warning. It now counts every row (only the height matters, which is what the docstring's rule says). Braggart's
    baseline went 3 → 2 warnings; Expired and Ballpark stay 0 / 0. Revert with `git diff` if you disagree.
11. **Pass direction** alternates left/right by round (the original's round-2 rule) rather than always left; the
    round card says which, and the private "on its way to Bob" card names the actual recipient. Set
    `passOffset` to 1 in `gen_mft.py` for always-left.
12. `testData` on the staging setup (6 test players, from the Braggart copy) was left untouched.

## Procedural notes for later builds

- No deck ⇒ no cards JSON is fine for the validator (Handshake/Wisecrack/Climb the Ladder ship that way); only
  `createDeck` triggers the sibling `_cards.json` check.
- Repeated-subexpression rule fires at 3 identical subtrees ≥ 80 chars in one action — `selectElement(players,
  spaIndex)` is 140 chars, so inside parallel blocks hoist it once (Sketchophone pattern) or use it ≤ 2× per action.
- `_check_widget_visibility` walks document order: a `createInput` before the first `createGenericCardWidget` is
  fine, and `removeWidget` at End round keeps the next round's inputs widget-free.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), round card (6 s), per-player "sent" card,
  one read-out card, one reveal card per trick (the payoff — ranks are the whole game), winner.
- feedback_animatebox_empty_list → ✓ `animateBox` always has exactly one winner (`winPlayer` is set by the first
  card evaluated since `bestRank` starts at 99).
- feedback_showscore_usage → ✓ once (+ secondScore) in beforeLoop; re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ `playable: availableCards` with no include/exclude — every card is legal
  by design (no suits, no follow rule).
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors / feedback_game_naming → N-A single team / ✓ own name, copy and art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in End round.
- feedback_card_game_required_setup → ✓ trick decks `public`, `changeLayout HIGHLIGHT/VERTICAL 45`,
  `setImagesRow` transparent 230 + `increaseHandHeight`, `showAllPlayersHands` after the deal.
- feedback_card_widget_defaults → ✓ wood texture on widget and hand.
- feedback_getcardfield_vs_getobjectfield → ✓ `getCardField` only in the `playCards` svc; dicts elsewhere.
- feedback_posthandlers_and_duration → ✓ `playOneRandomCard` on the timed `playCards`; `allConnectedUsers`
  duration on plays and inputs; the host vote is untimed-ish (120 s, Emeralds verbatim).
- feedback_trick_taking_design / feedback_secondscore_trick_taking → ✓ two-score model, ❤️ tricks reset
  unconditionally at End round, clap to all players.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no one-off cards (hands are per round).
- feedback_no_parallel_for_action_loops → ✓ bare `[]` trick loop with `isActionLoop` in the last group.
- feedback_parallel_block_patterns → ✓ smart blocks only (no dependent votes); per-branch keys prefixed `w`.
- feedback_voteresult_shape → ✓ no `voteResult.0` scalar reads outside the verbatim kit.
- describe: five keys, "My Favourite Things Overview", `3-6` both fields, `6 mins/round` = `timePerRound`, fixed
  section names, `icon.png`, no `<b>`, square banner → ✓.

## How to play-test it (Ankit)

1. ptr → New call → "My Favourite Things" → 3+ players → Start. Expect the rose welcome with the banner, the host's
   tutorial mixVote, then "Round 1: write your favourites!" and six private input boxes in a row, each headed by
   YOUR category in caps (every player should see a different category — item 1 above).
2. Type five favourites and one hated thing (leave one blank on someone to see "(left blank)"); after the sixth
   box you should get "Got it! … on their way to <the player after you>", then the read-out card listing every
   hand in a shuffled order, and your own hand should hold your neighbour's six words on pastel cards.
3. Trick 1: the leader is highlighted and told to lead; decks are labelled "Name: CATEGORY"; play any card.
   After the last card the labels must flip to "Name: #3" / "Name: BROKEN HEART" and the reveal card must name the
   lowest-rank card as the winner (+1, ❤️ count on the camera).
4. Engineer the two special cases: a #1 winning (winner +3, "Bonus +2" line) and a broken heart played into a trick
   that also has a #1 (the heart wins, and the player who WROTE the heart — not the one who played it — gets +1).
   A broken heart with no #1 on the table must lose.
5. After six tricks: the host vote appears with the widget hidden; "Keep scores" → round 2 should pass lists to the
   RIGHT (the round card says so and the "on its way to" name changes); "Reset scores" zeroes everyone.
6. "I'M SO DONE" → winner / share-the-win banner. Between rounds have a spectator join: they should arrive on the
   lowest score and receive a category in the next round.
