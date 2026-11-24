# Lunch Thief — build status (2026-09-20)

Retheme of Cheese Thief (Jolly Thinkers, 2020). 4–8 players, 4 mins/round, tags `social deduction, filler, icebreaker`.
Built on the wave-3 **Water Fight** skeleton (hidden Ludio roles, private per-player notifications from
precomputed spaIndex-aligned lists in smart-parallel blocks, a free-talk conversation group, one simultaneous
target vote, scripted resolution) with the standard kit in the validator-approved hoisted form. No card widget,
no deck — plain `dist` bundle. The night follows the original rulebook's hour/wake logic, the lone-waker peek and
the follower (accomplice) recruitment table by player count.

## Where it is

| | |
|---|---|
| Staging setup | `ff957ccd-a2f6-4557-a3da-24a869ca5870` on https://ptr.ludio.gg — name now **Lunch Thief** (was "Lunch Thief (WIP)"), type FULL |
| Deck | **none** — no cards anywhere (roles + notifications + votes), so no `lunch_thief_cards.json` and nothing on `/api/deck` (verified: no `lunch_thief*` deck rows) |
| Game JSON | `game_jsons/lunch_thief.json` — **0 errors / 0 warnings** (template baseline water_fight.json: 0 / 0) |
| Describe JSON | `game_jsons/lunch_thief_describe.json` — 0 / 0; url `dist` |
| Generators | `scripts/lunch_thief/gen_lunch_thief_images.py` (Pillow art + Cloudinary upload, sha1-verified, contact sheet), `gen_lunch_thief.py` (game JSON), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET diff; `--verify` for diff only; snapshots in `scripts/lunch_thief/staging_snapshots/`) |
| Content bank | none needed (wave-4 brief) |
| Push | PATCH raw 200, PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/lunch_thief/`, generated with Pillow, flat colour, no third-party art; all
version-less URLs, bytes verified by sha1 against the live URL, contact sheet eyeballed):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/lunch_thief/banner.png
- wallpaper 1600×900 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/lunch_thief/wallpaper.png
- role avatars 600×600 (Ludio role avatars, role cards, outcome images): `.../lunch_thief/colleague.png`, `.../thief.png`, `.../accomplice.png`
- night-state cards 900×600: `.../sleeping.png` (asleep), `.../fridge_full.png` (sandwich still there), `.../fridge_empty.png` (gone), `.../theft.png` (theft seen / caught), `.../sandwich.png` (reveal)
- hour-vote icons 600×600: `.../clock_1.png` … `.../clock_6.png` (also the peek-result and tutorial images)

Play: `https://ptr.ludio.gg/?setup=ff957ccd-a2f6-4557-a3da-24a869ca5870` (not opened by me — no live test, per brief).

## Roles and the recruitment table

Teams: `office` (#4EC1D0: colleague, the `isDefaultRole`) and `thieves` (#D83232: thief, accomplice).
`rolesPreset` carries 4–8 as 1 thief + N−1 colleagues; accomplices are assigned mid-round by `setRole`.

Accomplices recruited after 6 a.m. (`RECRUIT_TABLE` in `gen_lunch_thief.py`, one line to retune) — the Cheese Thief
follower rules:

| players | accomplices | from whom | who knows whom |
|---|---|---|---|
| 4 | 0 | — | no peeking either (original 4p variant) |
| 5 | 1 | a **witness** only; skipped when nobody saw the theft | accomplice knows the thief; the other witnesses are told who was recruited |
| 6 | 1 | any other player | accomplice knows the thief |
| 7 | 2 | any other players | accomplices know each other, **not** the thief (unless they saw the theft) |
| 8 | 2 | any other players | everyone on the thief side knows each other |

Fallbacks for a roster outside 4–8 mid-game: 2–3 → 0, 9–12 → 2.

## What a round does

1. **Round setup** — `hideRole` everyone; `thief = randomElement(players)`; `others`, `recruitQnt`, `peekAllowed = numPlayers ≥ 5`;
   every per-round list reset. **Deal roles** (repeat): `setRole` thief/colleague per player + `showRole` to self;
   role-card copy precomputed. **Role cards** (smart parallel, 7 s, private): "You are the Lunch Thief" / "You are a Colleague".
2. **Set your alarm** — `createVote` target_poll, six targets "1 a.m." … "6 a.m." with clock icons, `private`, 15 s,
   `oneClick`. Result read with `getVotersByAnswer(hourVote, hourTargets.k)` into `v1..v6`.
3. **Who is awake when** (repeat) — `pHour` = the hour p voted for (nested `contains` chain) or a random hour for a
   non-voter; builds `hours` (→ `hourOf = createDict(players, hours)`) and `awake1..awake6`.
   **Night setup** — `thiefHour = hourOf[thief]`; per hour `lone_h` (exactly one awake and not the thief),
   `peeker_h`, `peekTargets_h`.
4. **Prepare the night** (repeat) — per player, per hour: the report text/image — asleep ("Zzz"), or awake with the
   sandwich still there (h < thiefHour), the theft seen (h == thiefHour, names the thief), the fridge empty
   (h > thiefHour), or — for the thief — "you take the sandwich; watching you: …". Also `witnesses` (colleagues awake
   at the thief's hour).
5. **Hour 1 … Hour 6** — each a smart-parallel private card to every player (7 s; sleepers get the Zzz card so the
   night paces identically for everyone), followed by **Hour h peek** (skipped unless `peekAllowed` and `lone_h`):
   the lone colleague gets a private `createVote` target_point (8 s, `allowFewerAnswers`) to pick one player, then a
   private card "X visits the kitchen at N a.m." with that clock image.
6. **Recruit an accomplice** (skipped at 4 players, and at 5 when nobody witnessed) — thief-only private target
   vote (12 s, `randomSelectForOneAnswerTargetVote` so a pick is guaranteed, as the original's recruitment is
   mandatory); targets = witnesses at 5 players, everyone else at 6+. **Recruit a second accomplice** (7–8 players).
   **Accomplices switch sides** — `setRole accomplice`, `showRole` accomplices↔accomplices, accomplices→thief,
   thief→accomplices (skipped at 7). **After hours** (smart parallel, 9 s, per-action skip via `afterShow`):
   the thief's "your accomplices: …", each accomplice's briefing (naming the thief when allowed, naming their
   partner when there is one), and at 5 players the non-recruited witnesses' "X took it — and cut Y in".
7. **Morning** (6 s card) → **Morning meeting**: `createConversationGroup` for everyone (🥪) + the prod-proven
   Mafia discussion timer: `createVote` target_poll with one target "VOTE NOW", `get_needed_votes`,
   `neededVotes = (numPlayers+1) div 2`, 90 s → `destroyConversationGroups`.
8. **The vote** — `createVote` target_point, actors = targets = players, 20 s, `oneClick`, result hidden until
   the reveal; whole result cached as `dayVote`. **Count the votes** (repeat): `getVotersByAnswer(dayVote, p)` per
   player → `topVoted` (ties keep everyone tied, as in the rulebook) and an `arrows` dict voter → target.
9. **Outcome** — `thiefCaught = thief ∈ topVoted`; `colleagues = others − accomplices`; `thieves = thief + accomplices`.
   **Reveal** — `showRole` all → `drawArrows` (5 s, skipped if nobody voted) → "The search" card (who was pointed
   at, who the thief was and at what hour, the accomplices) → outcome card (success/failure sound) →
   `updateScore` ×3 (colleagues +2 | thief +3 | accomplices +2, each `skipCondition`-gated) → winner `animateBox`
   → 3-s pause, `currentMinScore` → **Play again?** (Emeralds host vote) → **Reset scores** → **End round**
   (`hideRole`, `checkWinCondition`) → **Change players** (both spectator flags, empty).

Scoring: thief searched → every colleague +2 (accomplices 0); else thief +3, accomplices +2. Roles re-dealt each round.

## Deviations / things I could not verify without a call (please read)

1. **`createCardVote` → `createVote type: target_point`** for the day vote. The brief says `createCardVote`, but
   the validator (and the engine, per the createCardVote memory note) requires a visible central card widget for it,
   and this game has none (`dist` bundle). Water Fight's shot vote uses the same target_point form.
2. **`timePerRound: 4` / "4 mins/round"** instead of the brief's 3. Worst case per round: 15 s alarm + 6×7 s night
   + up to five 8-s peeks + two 12-s recruit votes + 9 s briefings + 90 s talk + 20 s vote + ~25 s reveal ≈ 4 min.
   Drop `NIGHT_CARD_SECONDS`/`PEEK_SECONDS` in `gen_lunch_thief.py` to pull it under 3½.
3. **Recruitment is mandatory when it fires** (`randomSelectForOneAnswerTargetVote` on the thief's private
   target_point vote) — the brief's "may instead recruit" was read as the original's rule, where a witness always
   becomes a Follower at 5 players and the thief always touches K hands at 6–8. If Ankit prefers optional
   recruitment, set `allowFewerAnswers: true` and drop the postHandler (then `acc1` needs the `voteResult`
   accessor and a "no pick" guard). The postHandler on a `private` single-actor vote is proven only on
   Spycraft's `createCardVote`; Water Fight avoided postHandlers entirely.
4. **The witness rule at 6+ players**: in the original, a witness at 6–8 players is just a witness (the thief may
   or may not touch their hand later). Implemented the same: witnesses at 6+ get "you saw X take the sandwich" and
   the thief recruits from anyone — recruiting the witnesses is the thief's obvious play, as at the table.
5. **4-player variant**: the original gives everyone two dice (wake twice) and no peek/no followers. Implemented
   one hour per player, no peek, no accomplices. The two-dice twist is not built — say if it is wanted (it would
   need a second alarm vote and awake-set union).
6. **`private: true` on a `target_poll` `createVote`** (the alarm) — proven on target_point (Water Fight, unverified
   too); on a poll it is an assumption. If the six-clock poll shows other players' picks, swap the alarm to a
   `createInput type:number` 1–6 (clamped with `minValue`/`maxValue`) — the `v1..v6` derivation would change to
   per-player `equals` checks in the "Who is awake when" repeat.
7. **Computed `title`/`question` via `ifElse` of two cached strings** on the first recruit vote (witness wording at 5
   players vs. generic wording) — the validator accepts it; "any payload field can be computed" per the doc.
8. **Vote with no votes**: if nobody votes in the day vote, `topVoted` is empty → the thief walks. No random-vote
   postHandler on the day vote (a random accusation would be worse than an abstention).
9. **Self-targeting** in the day vote is not blocked (`targets: players` for everyone). A self-vote is a wasted
   vote; the thief voting for themself is their own problem.
10. **`showRole` self-to-self inside the deal repeat** and `showRole` between accomplices/thief — the same
    unverified form as Water Fight. At 7 players the thief's role is deliberately NOT shown to accomplices; a
    witness-recruit still knows the thief's name from their night card.
11. **Spectators see every notification** (engine behaviour), so a spectator sees the thief's card, every night
    report and the recruit briefings — same as Water Fight / Party Crasher.
12. **Non-voters at the alarm** get a random hour via `randomElement([1..6])` at the innermost `ifElse` — eager
    evaluation rolls it for everyone but only the non-voter's roll is used.
13. Peek targets include the thief (you can peek at anyone's calendar), and a lone thief never peeks — as in the
    original.
14. The pre-created staging copy carried Water Fight's storefront copy; the describe PATCH replaced
    name/banner/description/rules/tags/url. `testData` left as is.

Inherited from Water Fight / Party Crasher (still unverified — nothing in waves 1–3 has been play-tested):
smart-parallel private notifications with `to = createList(players[spaIndex])` reading spaIndex-aligned lists and
per-action `skipCondition`s inside the parallel block; `getVotersByAnswer` on a `private` target_point vote with
`actors = targets = players` (day vote) and on a poll answer string (prod: Super Dark's "ME!"); `setCachedObjectFieldsValues`
assigned back (`arrows`); `createDict(players, hours)` with cached key/value lists; `drawArrows` with a multi-key
dict and `duration: 5`; `getPlayersByRole`-free role bookkeeping (thief/accomplice lists are cached directly);
`changeLayout ANNULUS`; the hoisted tutorial mixVote / Emeralds play-again forms; `currentMinScore` granted to joiners;
`createConversationGroup` for all players (delete the two actions in "Morning meeting" if it changes audio routing).
New in this build and unverified: the `get_needed_votes` discussion timer is copied from prod Hungarian Mafia
(proven there), but here with `oneClick: true`.

## Standard kit / hoisting

- Tutorial: hoisted enigma mixVote (`tutorialTitle`, `everybodyNobodyTargets/Options`, `whoNeedsTutorial`), no
  colour overrides; 6 learner notifications + `tutorial:false`.
- Play-again: Emeralds vote with `playAgainTitle` / `wouldYouLikeTo` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; `playAgain`/`reset` saveValueInCache literals kept (parity). No widget, so no
  remove/restore around it.
- PostGame: Emeralds winner notification with `winnerHeaderFmt` + `winsWord`/`shareWinWord`; `endClip`
  (`startClip` in "First round"). `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`.
- 81 strings keys (no orphans): image vars `bannerImg`/`wallpaperImg`/`sleepImg`/`fullImg`/`emptyImg`/`theftImg`/
  `sandwichImg`, the lists `clockImgs` and `hourTargets` (+ `hourOptions`), the read-only dict `roleImgs`, every
  card/vote copy and `formatString` template, `voteNowTargets/Options`, the 🥪 indicator, `nobodyWord`. Nothing
  in strings is ever written; round state lives in `thief`/`hourOf`/`awake1..6`/`witnesses`/`accomplices`/… .
  `visualSettings` = cream `#FFF6DC` / ink `#1E2230` / ketchup `#D83232`; zero per-action colours.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`,
  `setRole colleague`, score ← `currentMinScore` cached at Reveal, `showScore`, `changeLayout ANNULUS`);
  `turnPlayerToSpectatorActions` (players/numPlayers, `changeLayout`); flags on the trailing empty "Change players"
  group, so the roster only changes between rounds — the next round's `recruitTable[numPlayers]` picks it up.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), role card, the six night cards (they ARE the
  mechanic), peek result, after-hours briefing, morning, two result cards, winner.
- feedback_animatebox_empty_list → ✓ `winners` is colleagues (≥ 3 at 4 players) or thief+accomplices (≥ 1) — never empty.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → ✓ office #4EC1D0 (blue side), thieves #D83232 (red side).
- feedback_game_naming → ✓ rethemed to Lunch Thief; own copy, own art; no Cheese Thief text, names or art.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip in First round, endClip in postGame.
- feedback_card_game_required_setup / card_widget_defaults / getcardfield → N-A no cards, no widget, no hands.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards to deal; joiners get a role next round.
- feedback_no_parallel_for_action_loops → N-A no action loops.
- feedback_parallel_block_patterns → ✓ every smart-parallel block only reads spaIndex-aligned lists, writes nothing;
  the after-hours block carries its skip per action, not on the stage.
- feedback_voteresult_shape → ✓ no `voteResult.0` unwrapping; list results go through a temp var + `selectElement`
  (`peekList`/`acc1List`/`acc2List`) or `getVotersByAnswer`.
- feedback_cache_repeated_subexpressions → ✓ `pIsThief`, `othersNames{h}`, `accNames`, `thiefName` hoisted (validator 0 warnings).
- feedback_posthandlers_and_duration → ✓ postHandler only on the two timed recruit votes, read as `lastActionResult` (the list).
- describe: five keys, "Lunch Thief Overview", `4-8` both fields, `4 mins/round` = `timePerRound 4`, fixed section
  names, `icon.png`, no `<b>` → ✓.
- staging upload → ✓ open API PATCH, round-trip verified. No memory note written (deliverables are the files above).

## How to play-test it (Ankit)

1. ptr → New call → "Lunch Thief" → 5+ players (bots fine; 5 exercises the witness rule, 7 the blind accomplices) →
   Start. Expect the cream/ketchup welcome with the banner, cameras in a ring, then the host's tutorial mixVote; run
   the tutorial once to read the 6 cards.
2. Each player gets a private role card (one "You are the Lunch Thief", the rest "You are a Colleague") and their
   own camera shows their role to them only. Then the six-clock "Set your alarm" poll (private, 15 s) — confirm
   nobody can see anyone else's pick.
3. The night: six "The office kitchen, N a.m." cards, one per hour, to everyone at once — sleepers get the Zzz card,
   the awake players their report. Check that two players who picked the same hour see each other's names; that
   someone who picked an earlier hour than the thief sees "still in the fridge" and a later one sees "GONE"; that a
   colleague awake at the thief's hour sees "you see X take the sandwich"; and that a colleague alone at their
   hour (5+ players) gets the peek vote and then "X visits the kitchen at N a.m." (the thief alone gets no peek).
4. After 6 a.m.: the thief's private recruit vote (at 5 players only if someone witnessed, and only among
   witnesses; at 6+ anyone; a second vote at 7–8). The recruit's camera should now show Accomplice to themself,
   the thief, and the other accomplice; the thief's role shows to accomplices except at 7 players. Then the
   after-hours cards: thief ("your accomplices: …"), accomplices (naming the thief, or the blind version at 7),
   and at 5 players the other witnesses ("X took it — and cut Y in").
5. "9 a.m." card, then the 90-second meeting with the VOTE NOW button — confirm it ends early once half have
   clicked and otherwise runs the full 90 s. Then the 20-s "Who is the Lunch Thief?" camera vote.
6. Reveal: all roles on cameras, arrows voter → target, "The search" card (who was pointed at / who the thief was
   and at what hour / accomplices), the outcome card, scores (+2 colleagues, or +3 thief and +2 accomplices), winner
   animation. Host "Keep scores" → round 2 re-deals a new thief; "Reset scores" zeroes; "I'M SO DONE" ends with the
   winner/share-the-win banner. Have a spectator join between rounds: they arrive as a Colleague on the lowest
   score and get a role card next round; roles are hidden again at "End round".
