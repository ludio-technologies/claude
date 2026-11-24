# Brain Freeze — build status (2026-09-20)

Retheme of Dokitto! Ice (Lana Inagaki). 2–5 players, 5 mins/round, tags `card game, filler, push your luck`.
Trick-taking with four ice-cream flavours × 1–10. **Must follow** the led flavour if you can (engine-enforced).
If every card in the trick is the led flavour the **highest** wins; if anyone broke, the **lowest** card of the
trick wins, any flavour, ties to the later card. The winner banks the cards and must take **one scoop** of a
flavour present in the trick from its tub (a click when several qualify); the last scoop of each tub is **fancy**
(×2). A **4th scoop = brain freeze**: the round ends at once and that player scores 0. Round score per player =
Σ over flavours (scoop weight × cards of that flavour captured); top scorer(s) take a **trophy**; **first to 3
trophies** wins. Built from Kryptonite's trick loop (Braggart ordinal roles) + Hearts' `playableInclude` follow
rule + Expired's `selectCentralWidgetDeck` click.

## Where it is

| | |
|---|---|
| Staging setup | `36753ed6-a469-4a1a-a043-8aff4a2b6429` on https://ptr.ludio.gg — name now **Brain Freeze** (was "Brain Freeze (WIP)", a Kryptonite copy). Raw + describe PATCHed (both 200), re-GET byte-equal to local for `raw` and all six describe keys. |
| Deck | **`4dc31fa8-cdde-474a-8b57-7aee418634f6`**, `script.name` = `brain_freeze_cards` — `GET /api/deck` had no row with that name (158 decks), so it was POSTed once (201); read-back equals local, 1 row. **Future updates must PATCH this id, never POST again.** |
| Game JSON | `game_jsons/brain_freeze.json` — **0 errors / 0 warnings** (template `kryptonite.json` baseline: 0 / 0) |
| Cards | `game_jsons/brain_freeze_cards.json` — 64 cards, 0 errors; sets `cards` (40 flavour cards), `scoops` (24), `all` |
| Describe | `game_jsons/brain_freeze_describe.json` — 0 / 0; url `dist_cards` (createDeck / createCustomDeck / createGenericCardWidget / dealDeck) |
| Generators | `scripts/brain_freeze/gen_brain_freeze_images.py` (Pillow art + Cloudinary, run with `/usr/bin/python3`; writes `brain_freeze_images.json` + a contact sheet), `gen_brain_freeze_cards.py`, `gen_brain_freeze.py` (game JSON), `push_staging.py` (snapshot → deck POST/PATCH → raw → describe → re-GET diff; `--verify` for diff only; snapshots in `staging_snapshots/`) |
| Content bank | none needed (brief) |
| Assets | Cloudinary `images/zee_games/brain_freeze/`: `banner.png` (1080², cone with three scoops and a wobbling sprinkled fourth, no text), `wallpaper.png` (1600×900 pale ice-blue with faint cone outlines), `cardback.png`, `empty_tub.png` (shown by an emptied tub), `spacer.png` (transparent widget filler), 40 faces `<flavour>_<n>.png` (500×750: cone + scoop with the number, flavour band, corner indices) and 24 scoop cards `scoop_<flavour>_<k>.png` (k = 6 is the FANCY ×2 face with sprinkles). All version-less URLs, every one of the 69 uploads sha1-verified against the live URL. Map in `scripts/brain_freeze/brain_freeze_images.json`. |

Play: `https://ptr.ludio.gg/?setup=36753ed6-a469-4a1a-a043-8aff4a2b6429` (not opened by me — no live test, per brief).

## Rules as implemented (research/tricks/dokitto-ice.md is the authority)

| rule | implementation |
|---|---|
| 40 cards, 4 flavours × 1–10 | set `cards`; strawberry / mint / blueberry / mango, `weight = flavourIdx·10 + rank` so hands sort by flavour |
| deal | 10 each for 2–4 players, 8 each for 5 (`cardsPerPlayer` dict; the undealt rest sits in the deck) — see assumption 1 |
| must-follow | `fetchHandField(player, "suit")` → `contains` → `playableInclude.suits` = `[ledSuit]` if held, else all four (leader: all four). `playOneRandomCard` on timeout |
| all followed → highest wins; anyone broke → lowest wins, ties to the later card | `allFollowed` accumulated per card; effective value = rank or −rank; `greaterThanOrEqual` in play order from −1000 |
| winner takes a scoop of a flavour in the trick | `presentTubs` built per card; `eligibleTubs` = present ∧ tub not empty; 1 eligible → automatic; >1 → `selectCentralWidgetDeck` on the tub decks (15 s / 1 s if disconnected, `defaultSelect` = first eligible); 0 → no scoop |
| scoop stacks (plain, fancy on top worth double) | each tub is a custom deck filled with `scoop_<f>_1..6` every round; the k-th taken is `scoop_<f>_k`, k = 6 is FANCY (×2); `tubTaken[f]` tracks k; tub label shows scoops left / "last one is FANCY x2" / "empty" (+ `emptyImage`) |
| cone holds 3; a 4th throws you out, round ends at once, you score 0 | scoop moved to `videobox_<winner>` (face-up cone); `scoopCount` = secondScore 🍨; `winnerScoops ≥ 4` → `frozenPlayer`, `roundOver`, 8-s BRAIN FREEZE card with the `failure` sound; the trick loop exits after the sweep; Score round gives the frozen player 0 |
| score: each scoop × matching-colour cards in your pile | `scoopMult[p_f]` (Σ scoop values) × `cntBySuit[p_f]` per flavour, summed |
| round's top scorer takes a trophy | non-frozen players on `bestRound` each get `updateScore delta 1` (ties share); 15-s results card lists every player's flavour arithmetic |
| first to 3 trophies | `champion = getMaxCurrentScore ≥ 3` → `playAgain = false`, play-again vote skipped, `gameOverCondition` fires at End round |

## What a round does (one gameLoop iteration)

1. **Round setup** — reset per-round dicts, `startClip`, shuffle + `dealDeck handSize` (weight asc), `showAllPlayersHands`,
   fill the four tubs from the `scoops` deck (`moveCards cardNames`), label tubs, widget (row 1 trick piles, row 2 tubs;
   dims `{2:[2,4],3:[2,4],4:[2,4],5:[2,5]}` padded with transparent spacer decks), 8-s round card naming the leader.
2. **Tricks** (`[]` loop): Trick start (fresh widget), Show order (1st…5th fake roles), Label trick decks, Play card loop
   (`playableInclude.suits`, 25 s / 1 s, leader's pile → "Alice led MINT", a void player's pile → "Bob has no MINT!"),
   Evaluate winner, **Pick scoop** ("takes it!" label, clap + `animateBox`, tub click when needed), **Take scoop** (scoop →
   cone, tub + pile relabelled "Alice takes a MINT scoop" / "…the FANCY MINT scoop!", 🍨 secondScore, freeze card),
   Bank trick, End trick (2-s pause, sweep to `won_<idx>`, winner leads, loop ends when hands are empty or `roundOver`).
3. **Score round** (repeat) → **Award trophies** (repeat, `delta 1`) → **Round results** (champion check + 15-s card,
   `success` sound) → **Play again vote** (Emeralds host vote, widget hidden; skipped when someone has 3 trophies) →
   Reset scores (if chosen) → **Return cones** (videobox → `scoops`) → **Return tubs** → **End round** (secondScore → 0,
   `recallCards`, trick + won decks → deck, `removeWidget`, `endClip`, `roundIndex++`, `currentMinScore`;
   `checkWinCondition`) → **Change players** (both spectator flags; players / numPlayers / deck lists / widget layout /
   leader rotate).

## Standard kit / hoisting

- Welcome notification with the host `formatString`; tutorial `createMixVote` in the validator-approved hoisted form
  (Kryptonite / Expired / MFT), `"Everybody!"` literal in its svc; "Tutorial" group of 4 learner cards ending in
  `tutorial:false`.
- Play-again vote + postGame winner notification from Emeralds (hoisted targets/options; `I'M SO DONE` /
  `Reset scores` literals kept in svc). `winnersInfo.userIds = getPlayersWithMaxScore`. `showScore` ×2 in
  `beforeLoopActions` (main "($1) 🏆" trophies, second "($1) 🍨" scoops this round).
- `strings.Default`: 46 keys — every header/text/question/label format, `bannerImg` / `wallpaperImg`, vote targets +
  options, `flavourNames`, both score formats. `visualSettings` ice palette `#e6f2fb / #1e345c / #5c78dc` +
  `increaseHandHeight` + wood `cardHandBackgroundImage`; no per-action colours anywhere.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers/trickDecks/wonDecks/
  widgetDecks, `setRole`, score ← `currentMinScore`, both `showScore`s, `createVideoboxDecks` rebuilt, `changeLayout`);
  `turnPlayerToSpectatorActions` (`recallCards oldPlayer → deck`, their cone → `scoops`, lists, videobox decks,
  `changeLayout`). Transitions fire only at the trailing group, i.e. between rounds after End round has emptied every
  hand, cone and tub. The deck itself does not depend on the player count (only the hand size does), so no deck
  re-creation.

## Deviations from the brief / original, assumptions, and things I could not verify without a call

1. **Deal for 2, 3 and 5 players.** The research only states "deal 10 each (4p)". I deal 10 each for 2–4 players (the
   undealt 10–20 cards sit out unseen, reshuffled every round) and 8 each for 5 players (whole deck). If the original
   deals the whole deck at 2–3 players (20 / 13 each), change `CARDS_PER_PLAYER` in `gen_brain_freeze.py`.
2. **Must-follow, not free play.** The wave-4 brief's parenthetical says "original: you MAY break flavour — no
   enforcement", but the research file (the saved authority; BGG/Arclight pages are blocked from here and the
   `dokitto-ice.rules.md` it cites is not in the repo) says **Must-follow**, so following is enforced via
   `playableInclude.suits`. Breaking therefore only happens when a player is void. To switch to free play, set
   `playableSuits` to `FLAVOURS` unconditionally (one line) and reword `tut1Text` / `playACard` / the describe.
3. **Round ends at once on the 4th scoop** (research), not "keep playing but can't win" (brief's alternative). The
   frozen player's 4th scoop is still moved onto their cone so everyone sees the overflow.
4. **Scoop supply: 6 per flavour, the 6th fancy.** The research says the top "fancy" scoops are worth double and you
   take from the bottom of the stack; the counts are not given. I chose 5 plain + 1 fancy per flavour (24 scoop cards).
   If a tub is empty and it was the only flavour in the trick, the winner takes **no** scoop (rare: needs 7 tricks
   of one flavour in a round). Ties on the round score share the trophy; a round where every non-frozen player scores 0
   hands everyone a trophy (not specified in the research).
5. **`selectCentralWidgetDeck` with `cached.defaultSelect`** (Expired uses a preset literal) and
   **`getCachedObjectValue(lastActionResult, winner, defaultValue: cached chosenTub)`** — same result shape as Expired's
   `{userId: deckId}`, cached default is new. Symptom if wrong: the first eligible tub is always taken.
6. **`moveCards` with `cached.cardNames` from a scoop-name list** (Expired uses `computed createList`) and
   **`cached.from` / `cached.to` on the same action** — payload-merge shapes, unverified in combination. Also the tub fill
   at Round setup passes a 6-name preset `cardNames` list.
7. **`createCustomDeck` `emptyImage`** for the tubs and the transparent spacers — prod pattern (Expired's `pass` deck,
   Enigma, BS); an empty tub should show the grey "EMPTY" face and the spacers should render as blank slots. If empty
   decks render a placeholder instead of the transparent PNG, the 2-, 3- and 5-player grids will show grey boxes.
8. **`showScore` with a cached `format` on the MAIN score** ("($1) 🏆") — the second-score format is proven
   (Kryptonite); the main-score format is the same payload merge but unproven in a shipped game.
9. **`getMaxCurrentScore`** read right after the trophy `updateScore` (different group) for the 3-trophy check.
10. **`createVideoboxDecks` face-up** (default) as the cone: three scoop cards stacked in the video box should show the
    top scoop + a counter. Unverified how a videobox deck renders a stack of three.
11. **`fetchHandField(player, "suit")`** for the follow rule — Hearts (prod) and Braggart use exactly this.
12. Inherited from Kryptonite (unverified there too): `getCardField(cardId, "suit" | "rank")` in the `playCards` svc,
    `emptyAction preset.delay`, `moveCards` from a cached deck LIST to a cached single deck, `incObjectFieldValue`
    with a computed single-key `ids`, `setCachedObjectFieldValue` with a computed `add(...)`, the Emeralds `winner`
    engine var, dotted cached refs into lists, the transparent `setImagesRow 230` + `increaseHandHeight`.
13. **`formatString` with 10 args** (`resultLine`) — Kryptonite used 8.
14. **Deck labels** may truncate on the 2×5 five-player grid ("Alice takes the FANCY STRAWBERRY scoop!").
15. `testData` on the staging setup (6 test players, from the Kryptonite copy) was left untouched — this game caps at
    5 players, so an auto-game with the test data would exceed `maxPlayers`.

## Procedural notes

- No content bank (brief). Card art is 69 uploads; new public_ids served the exact bytes immediately (sha1 match on
  all 69). Re-renders stamp a `rendered` tEXt chunk so a re-upload + `invalidate=true` purges the edge.
- BGG (`boardgamegeek.com`, 401/403) and the search engines were unreachable from this session, so the follow rule was
  taken from the saved research file rather than re-verified against the publisher's rules.
- Scratch files were prefixed `bf_` in the shared scratchpad.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), 8-s round card, one BRAIN FREEZE card only when
  it happens, one 15-s results card per round, winner. No per-trick card; scoop choice is a widget click.
- feedback_animatebox_empty_list → ✓ `animateBox` always has exactly one winner (`bestValue` starts at −1000 and
  `>=` guarantees the first card sets `winPlayer`).
- feedback_showscore_usage → ✓ once (+ secondScore) in beforeLoop; re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ `playable: availableCards` + `playableInclude.suits` enforcing the follow
  rule; the leader and a void player get all four flavours.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate (host vote, or forced off at 3 trophies) +
  `getPlayersWithMaxScore`.
- feedback_default_team_colors / feedback_game_naming → N-A single team / ✓ own name, copy and art; no publisher text,
  card names or art reproduced.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in End round.
- feedback_card_game_required_setup → ✓ widget decks all `public`, `changeLayout HIGHLIGHT/VERTICAL 45`, `setImagesRow`
  transparent 230 + `increaseHandHeight`, `showAllPlayersHands` after the deal.
- feedback_card_widget_defaults → ✓ wood texture on widget and hand.
- feedback_getcardfield_vs_getobjectfield → ✓ `getCardField` only in the `playCards` svc; dicts elsewhere.
- feedback_posthandlers_and_duration → ✓ `playOneRandomCard` on the timed `playCards`; `allConnectedUsers` duration on
  every single-actor action (play, tub click); host vote 120 s (Emeralds verbatim).
- feedback_trick_taking_design / feedback_secondscore_trick_taking → ✓ two-score model (🏆 trophies, 🍨 scoops this
  round, reset unconditionally at End round), clap to all players.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score, role, lists, widget layout, videobox decks, layout; no one-off
  cards (hands, cones and tubs are per round).
- feedback_no_parallel_for_action_loops → ✓ bare `[]` trick loop with `isActionLoop` in the last group.
- feedback_parallel_block_patterns → ✓ smart blocks only (show order / labels); no dependent votes.
- feedback_voteresult_shape → ✓ no `voteResult.0` scalar reads outside the verbatim kit.
- feedback_card_json_required_fields / feedback_card_sets_format → ✓ validator-clean, unique names, sets are
  `{name: 1}` dicts.
- feedback_widget_hide_around_votes → ✓ remove/restore around the play-again vote; the tub choice is a widget click,
  not a vote.
- feedback_create_deck_and_roles → ✓ both `createDeck.name` = `brain_freeze_cards` = cards `script.name` (the second
  with `customName: scoops`); roles list present.
- describe: five keys, "Brain Freeze Overview", `2-5` both fields, `5 mins/round` = `timePerRound`, fixed section
  names, `icon.png`, no `<b>`, square banner without text, tags from the prod set → ✓.
- staging: deck POST (id above) + raw + describe PATCH, re-GET matches → ✓.

## How to play-test it (Ankit)

1. ptr → New call → "Brain Freeze" → 3+ players → Start. Expect the ice-blue welcome with the cone banner, the host's
   tutorial mixVote, then "Round 1: scoop carefully" and a 10-card hand (8 with five players) sorted by flavour. The
   widget should show the trick piles on top and four labelled tubs ("STRAWBERRY - 6 scoops") underneath, blank slots
   where the rows are padded.
2. Trick 1: the leader is highlighted with the "you lead" prompt and 1st…Nth roles show on cameras. After the lead,
   check a follower who HOLDS the led flavour can only click that flavour (other cards greyed), while a void player can
   click anything and their pile reads "Name has no MINT!". Let one player time out (25 s) to confirm a random legal
   card is played.
3. Resolution: an all-followed trick goes to the highest card; a broken trick to the lowest card of any flavour (equal
   numbers → the later card). "Name takes it!" + clap + animation. If the trick held only one flavour (or only one
   tub still has scoops) the scoop is taken automatically; if several, only the winner gets "click a tub" with just the
   eligible tubs clickable (15 s → first eligible tub). The scoop card should land on the winner's video box, the tub
   counter drops by one and its label updates, the pile reads "Name takes a MINT scoop", 🍨 on their camera goes to 1.
4. Force a freeze: let one player win four tricks. On the 4th scoop expect the BRAIN FREEZE card with the buzzer, the
   4th scoop still on their cone, no more tricks, then the results card with "Name: BRAIN FREEZE - 0 points" and
   everyone else scored as scoops × matching cards.
5. Normal round end: after the last trick the results card lists each player's "strawberry 2x3, mint 0x2, …" line and
   the header names the trophy winner(s); 🏆 goes up by 1 on their camera; take the 6th scoop of a tub to see the
   FANCY ×2 face and "last one is FANCY x2" label beforehand. Cones and tubs should empty before the next round and the
   tubs refill to 6.
6. Host vote (widget hidden): "Keep scores" → round 2 with the lead rotated one seat and 🍨 back to 0; "Reset scores"
   zeroes trophies; "I'M SO DONE" → winner / share-the-win banner. Reach 3 trophies: the vote must be skipped and the
   winner banner shown straight after the results. Between rounds have a spectator join: they arrive on the lowest
   trophy count, get a cone, and are dealt in next round (a 5th player turns hands into 8 cards).
