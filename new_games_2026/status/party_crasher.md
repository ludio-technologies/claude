# Party Crasher — build status (2026-09-19)

Retheme of Spyfall. 3–10 players, 8 mins/round, tags `social deduction, icebreaker, filler`. Built from the
`concealment` template's word-grid pattern (30 text cards in a `GenericCardWidget`, a guests-only marker label on
the real deck, the caught-crasher-guesses-on-the-grid flow) with the standard kit in the validator-approved
hoisted form (tutorial mixVote as shipped in shark/expired, Emeralds play-again vote + postGame winner as in
willpower/expired).

## Where it is

| | |
|---|---|
| Staging setup | `ca05b40d-7bb7-4a1b-992e-04eb12bd0eef` on https://ptr.ludio.gg — name now **Party Crasher** (was "Party Crasher (WIP)"), type FULL |
| Deck | **none** — the grid is `createCustomDeck` + `createCard` at runtime (Concealment's approach), so no `party_crasher_cards.json` and nothing on `/api/deck` (verified: no `party_crasher*` deck rows) |
| Game JSON | `game_jsons/party_crasher.json` — **0 errors / 0 warnings** (template baseline concealment.json: 1 / 4) |
| Describe JSON | `game_jsons/party_crasher_describe.json` — 0 / 0; url `dist_cards` |
| Generators | `scripts/party_crasher/gen_party_crasher_images.py` (Pillow art + Cloudinary upload, sha1-verified), `gen_party_crasher.py` (bank → game JSON), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET diff; `--verify` for diff only; snapshots in `scripts/party_crasher/staging_snapshots/`) |
| Content bank | `new_games_2026/content/party_crasher.json` v2 — all 68 items (32 locations + 36 events, 7 roles each) loaded verbatim into `strings.Default.partyBank`; `kind` is carried but never used (one mixed draw pool) |
| Push | PATCH raw 200, PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/party_crasher/`, generated with Pillow, flat colour, no third-party art; all
version-less URLs, bytes verified by sha1 against the live URL):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/party_crasher/banner.png
- wallpaper 1600×900 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/party_crasher/wallpaper.png
- grid_bg 1400×700 (widget background) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/party_crasher/grid_bg.png
- end_party 780×600 (the END THE PARTY button deck) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/party_crasher/end_party.png
- guest 600×600 / crasher 600×600 (role avatars + notification images) — `.../party_crasher/guest.png`, `.../party_crasher/crasher.png`

Play: `https://ptr.ludio.gg/?setup=ca05b40d-7bb7-4a1b-992e-04eb12bd0eef` (not opened by me — no live test, per brief).

## What a round does

1. **Round setup** — crasher = random player, never the same as last round (`listsSubtract(players, crasher)`,
   falling back to everyone); `setRole guest` to all then `setRole crasher`; `roundNames` = 30 random parties from
   the 68 (`randomElementsList`, distinct); `realName` = random from those 30, preferring parties not yet used this
   game (`usedNames`), so the same party is not the answer twice; `realDeck` = the grid deck holding it; `realRoles`
   = that party's 7 roles shuffled. Re-drawn every round.
2. **Assign guest roles** (repeat numPlayers) — guest i gets `realRoles[i mod 7]` (distinct up to 7 guests, i.e. 8
   players; 9–10 players share two roles). Per-player invitation text/image are precomputed into two dicts keyed by
   player index.
3. **Populate grid** — 30 `createCard`s (`fontHeightPercentage` 12, ratio 1.3, cream card, plum text) into decks
   `p_r_c`, 0.05 s apart. Widget is `[5, 7]`: five rows of six names plus a right-hand control column whose middle
   slot is the **END THE PARTY** button deck (an `emptyImage` deck, label "Host only") and whose other four slots
   are transparent filler decks.
4. **Invitations** (smart parallel, one private 12-s notification per player): guests get "You are at: X / Your
   role: Y"; the crasher gets "You are the Crasher!". Then the real deck gets the label "⭐ YOU ARE HERE ⭐" with
   `labelInspectors: guests` (Concealment's ❕❕❕ trick) so guests never lose track of the party, and a
   `createConversationGroup` for everyone (🥂 indicator).
5. **Party clock** (a `[]` loop) — one `selectCentralWidgetDeck` on the 30 name decks + END, actors = host ∪
   crasher, `duration = partyTimeLeft` (starts at 480 s), `defaultSelect` END. Result `{userId: deck}`:
   - crasher clicked a party → `isCrasherGuess` (their guess is locked; round ends);
   - host clicked END (or the timer ran out) → `isHostEnd` / `isTimeUp`;
   - anything else (a non-crasher host clicking a name) → ignored; the loop restarts with the remaining time
     (`getRemainingTimer("select_central_widget_deck")`, clamped to ≥ 3 s).
6. **Party over** → `destroyConversationGroups`, reminder sound.
7. **Crasher calls it** (only if the crasher clicked): "X crashes the party! ... 'This is the <guess>!'".
   **Accusation** (otherwise): `createCardVote`, everyone votes at a camera, `get_majority`, 60 s, live results;
   `accused = voteResult[0]` or "nobody"; `isCaught = accused == crasher`.
8. **Crasher escaped** (not caught): reveal + crasher +2 + winner animation. **Crasher caught**: "You caught the
   Crasher, X!" then a 30-s SCWD for the crasher on the 30 names (random `defaultSelect`; 1 s if disconnected).
   **Guess result** (after a call or a catch): right → crasher +2; wrong → every guest +1; matching sound/animation.
9. **Review round** — `showRole` to all, the real deck highlighted gold, host clicks it to continue (20 s).
10. **Cleanup** (label + inspectors reset, cards → `discard`, `removeWidget`, `currentMinScore`) → **Play again?**
    (Emeralds host vote, every round) → **Reset scores** (`skip: !reset`) → **End round** (`hideRole`,
    `restoreWidget`, `checkWinCondition`) → **Change players** (both spectator flags, empty).

Scoring per the spec: crasher not caught → crasher +2; caught or called, guess right → crasher +2, guests 0;
guess wrong → guests +1 each. No accuser bonus (spec didn't ask for one).

## The "guess now" decision — SCWD instead of a dependent parallel block (please read)

The brief asked for the crasher's "I know the party — guess now" as a private `createVote` in a **dependent
parallel block** with the timer, and a host-only `createConfirmation` to end early, "if you can do it cleanly".
I built the equivalent functionality a different way and want to be upfront about it:

- The party phase is a single multi-actor `selectCentralWidgetDeck` (actors = host + crasher, `neededVotes`-style
  first-click termination, the proven Squarefall/Quantum Pitfall shape). The crasher guesses by **clicking the
  party in the grid** — one click instead of vote-then-grid — and the host ends early with the END THE PARTY deck.
- Why not the dependent block: (a) `createConfirmation` cannot terminate a dependent block — `conditions` key on
  vote **target strings**, so the host's early-end would have had to be a one-target `createVote` anyway (Royal
  Mafia's NOMINATE pattern); (b) both votes would sit on top of the 30-name grid for the whole 8 minutes for the two
  players who need it most — the crasher's private modal and the host's timer modal — which is exactly the
  "vote squishes the widget" problem the validator warns about (it would have been 2 warnings, not 0/0); (c) the
  stopped-vote result semantics (`stopAllVotes` → what `lastActionResult.voteResult` holds) are only inferable from
  Royal Mafia, and I could not play-test.
- Cost: only host and crasher can click, so the visible countdown lives in the SCWD prompt. `privatePrompt` is NOT
  set, so by the engine's default the prompt (and, I believe, its timer) is shown to everyone — **please confirm
  on staging that guests see the question/countdown**; if they don't, the fallback is `actors: players` (the loop
  already ignores non-crasher/non-END clicks, one-line change in `gen_party_crasher.py`, `partyActors`).
- If you still want the literal dependent-parallel build, it is a contained swap of the "Party clock" loop for two
  `createVote`s (Royal Mafia Discussion/Prince shape, both with `duration` 480 so neither can hang).

## Deviations / things I could not verify without a call

1. **Multi-actor `createCardVote`** (`actors: players`, `targets: players`, `get_majority`, 60 s) — shipped uses are
   single-actor (Spycraft, Rainbow Blackjack). The result is read like a createVote (`lastActionResult.voteResult`
   → list; empty = no majority = crasher escapes). If the engine returns the plurality at timeout instead of an empty
   list, "no majority" simply never happens (the top-voted player is accused) — playable either way. If
   `get_majority` is not supported on createCardVote, switch to Concealment's `createVote type:target_point` (the
   template does exactly that with the grid visible; costs one validator warning).
2. **SCWD remaining-time loop** — `getRemainingTimer("select_central_widget_deck")` is the id per
   `feedback_getremainingtimer_scwd` / Quantum Pitfall; `partyTimeLeft = max(remaining, 3)`, `isTimeUp = remaining < 3`.
   A timeout returns `defaultSelect` END, so the loop exits on either signal. Check: host misclick on a name during
   the party should silently resume with the remaining time, not restart at 8:00.
3. **Crasher's click is final** — no "are you sure" (createConfirmation is a Ready-gate, not yes/no, and a binary
   vote would squish the grid). The invitation, the tutorial and the SCWD prompt all say so. Cards have
   `enlargeOnHover`.
4. **Role reminder** — the guest role is only in the 12-s invitation (no fake-role display: `showFakeRole` needs
   predefined role ids, and there are 476 roles). The party itself is always visible to guests via the deck label.
5. **`useDefaultRoles: true` + `rolesPreset`** for 3..10 (crasher 1 / guest n−1) both present: the validator requires
   `useDefaultRoles` for `isDefaultRole`, Concealment ships presets. Round setup re-assigns roles anyway.
6. **Grid text fit** — 30 cards at `[5, 7]`, ratio 1.3, `fontHeightPercentage` 12, natural case (not uppercase — the
   longest name is "World Cup final viewing party", 29 chars). Concealment uses 15 for single words. If names
   clip, drop to 10 (blank_in_four_words uses 10 at ratio 1.6). `changeLayout` percent is 45 (Quantum Pitfall's
   5×6 grid uses 45; Concealment 50).
7. **Spectators see every notification**, so a spectator sees all invitations (engine behaviour, same as Expired).
8. **9–10 players**: two guests share a role (7 roles per party). The bank note said "groups up to 8"; the spec
   said 3–10, so wrap-around it is.
9. `createConversationGroup` with all players / `private: false` is used purely as the spec asked (indicator 🥂);
   if it changes anyone's audio routing on staging, delete the two actions in "Party start"/"Party over".
10. The pre-created staging copy carried Concealment's storefront copy; the describe PATCH replaced
    name/banner/description/rules/tags/url. `testData` left as is.
11. Deck labels/inspectors: name decks are created with `inspectLabel: true`, `labelInspectors: players` and an empty
    label (Concealment); only the real deck's label is set per round and reset in Cleanup.

## Standard kit / hoisting

- Tutorial: hoisted enigma mixVote (`tutorialTitle`, `everybodyNobodyTargets/Options`, `whoNeedsTutorial`), no
  colour overrides; 5 learner notifications + `tutorial:false`.
- Play-again: Emeralds vote with `playAgainTitle` / `wouldYouLikeTo` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; `playAgain`/`reset` saveValueInCache literals kept (parity). Widget is removed in
  Cleanup before the vote and restored in End round.
- PostGame: Emeralds winner notification with `winnerHeaderFmt` + `winsWord`/`shareWinWord`; `endClip`.
  `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`.
- 51 strings keys (no orphans) incl. `bannerImg`/`wallpaperImg`/`gridBgImg`/`guestImg`/`crasherImg`, every notification/SCWD/vote
  copy, the deck labels, the 🥂 indicator, and `partyBank`. `partyBank` is never written; `usedNames` and the two
  invite dicts hold round state. `visualSettings` = cream `#FFF3D9` / plum `#3B1F4D` / pink `#E0407A`; zero
  per-action colours. Teams: guests `#4EC1D0`, crasher `#E0407A`.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`,
  `setRole guest`, score ← `currentMinScore` cached at Cleanup, `showScore`, `changeLayout`);
  `turnPlayerToSpectatorActions` (players/numPlayers, `changeLayout`); flags on the trailing empty "Change players"
  group, so transitions only happen between rounds when no roles/decks are live.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), one invitation each, one result card per outcome, winner.
- feedback_animatebox_empty_list → ✓ `crasher` is always 1 player; the guests animateBox is skipped on a correct guess, and guests ≥ 2 with minPlayers 3.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A (hidden-role teams, not red/blue).
- feedback_game_naming → ✓ rethemed to Party Crasher; own copy, own art, own party/role bank.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip in Setup board, endClip in postGame.
- feedback_card_game_required_setup → ✓ all widget decks `public: true`, `changeLayout VERTICAL`; no hands → no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate: plum confetti `grid_bg` instead of wood (party theme).
- feedback_getcardfield_vs_getobjectfield → ✓ neither is used on cards; guesses are mapped deck → name through `roundNames`/`nameDecks` (no card read at all).
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards/hands to deal.
- feedback_no_parallel_for_action_loops → ✓ party loop is a bare `[]` list with `isActionLoop` set in its last group.
- feedback_parallel_block_patterns → ✓ one smart-parallel block (Invitations) writes nothing to cache; no dependent blocks (see decision above).
- feedback_select_central_widget_deck_result → ✓ `getObjectKeys`/`getObjectValues` on `lastActionResult`, with append-fallbacks.
- feedback_voteresult_shape → ✓ `voteResult` read as a list and unwrapped with `selectElement(append(...), 0)`.
- feedback_widget_hide_around_votes → ✓ removeWidget/restoreWidget around the play-again vote; the accusation uses createCardVote (board stays).
- describe: five keys, "Party Crasher Overview", `3-10` both fields, `8 mins/round` = `timePerRound 8`, fixed section names, `icon.png`, no `<b>` → ✓.
- staging upload → ✓ open API PATCH, round-trip verified. No memory note written (deliverables are the files above).

## How to play-test it (Ankit)

1. ptr → New call → "Party Crasher" → 3+ players (bots fine) → Start. Expect the cream/plum/pink welcome with the banner, then the host's tutorial mixVote; run the tutorial once to read the 5 cards.
2. Round 1: the widget should show 30 party names in a 5×6 block with the pink END THE PARTY button in the right-hand column (middle row); check the longest names fit the cards and that hovering enlarges them.
3. Each player gets one invitation: guests see party + role (all the same party, different roles), the crasher only "You are the Crasher!". Guests — and only guests — should see "⭐ YOU ARE HERE ⭐" under the real party.
4. Party phase: confirm everyone sees the prompt/countdown (see the SCWD decision above). As the host, click a party name → nothing should happen except the prompt resuming with the remaining time; click END THE PARTY → straight to the accusation vote. In another round, as the crasher, click a party → "X crashes the party!" and the result immediately.
5. Accusation: everyone clicks a camera; majority on the crasher → "You caught the Crasher" then the crasher's 30-s grid guess; right = crasher +2, wrong = every guest +1. No majority → "The Crasher got away" +2. Then showRole reveals everyone, the real party pulses gold, host clicks it to continue.
6. Host "Keep scores" → round 2 must redraw a different 30-name subset and a different crasher; "Reset scores" zeroes; "I'M SO DONE" ends with the winner/share-the-win banner. Have a spectator join between rounds: they should arrive as a guest on the lowest score and get an invitation next round.

## 2026-09-27 (second pass) — on staging, read-back MATCH
- Guest-role flavour removed everywhere: invitation text, tutorial, rulebook, Guest role description. The strings
  now carry `partyNames` (names only).
- At the review the Crasher's guess (if any) is highlighted magenta, then the real party gold.
- A bot Crasher can't click the grid mid-party: `partyActors` = host + (Crasher ∩ allHumanPlayers). It is one
  selectCentralWidgetDeck (first click ends it), so there is no parallel block to skip.
