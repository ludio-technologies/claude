# Water Fight — build status (2026-09-20)

Retheme of Crossfire (Plaid Hat, 2017). 5–10 players, 5 mins/round, tags `social deduction, filler, icebreaker`.
Built on the wave-1 **Party Crasher** skeleton (hidden Ludio roles, per-player private notifications from
precomputed data in smart-parallel blocks, a free-talk conversation group, one simultaneous target vote) with the
standard kit in the validator-approved hoisted form. No card widget, no deck — plain `dist` bundle. Airlock's
scripted-resolution idea (two `repeat` passes over players, flags, then one outcome group) drives the shootout.

## Where it is

| | |
|---|---|
| Staging setup | `81f316ae-af8d-4ceb-9849-2dcb4aa7de85` on https://ptr.ludio.gg — name now **Water Fight** (was "Water Fight (WIP)"), type FULL |
| Deck | **none** — no cards anywhere (roles + notifications + votes), so no `water_fight_cards.json` and nothing on `/api/deck` (verified: no `water_fight*` deck rows) |
| Game JSON | `game_jsons/water_fight.json` — **0 errors / 0 warnings** (template baseline party_crasher.json: 0 / 0) |
| Describe JSON | `game_jsons/water_fight_describe.json` — 0 / 0; url `dist` |
| Generators | `scripts/water_fight/gen_water_fight_images.py` (Pillow art + Cloudinary upload, sha1-verified), `gen_water_fight.py` (game JSON), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET diff; `--verify` for diff only; snapshots in `scripts/water_fight/staging_snapshots/`) |
| Content bank | none needed (wave-3 brief) |
| Push | PATCH raw 200, PATCH describe 200; re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/water_fight/`, generated with Pillow, flat colour, no third-party art; all
version-less URLs, bytes verified by sha1 against the live URL):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/water_fight/banner.png
- wallpaper 1600×900 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/water_fight/wallpaper.png
- squirt 900×600 (countdown card / tutorial) — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/water_fight/squirt.png
- role avatars 600×600 (Ludio role avatars, claim-board icons, notification images): `.../water_fight/counsellor.png`,
  `.../lifeguard.png`, `.../prankster.png`, `.../camper.png`, `.../wet_blanket.png`

Play: `https://ptr.ludio.gg/?setup=81f316ae-af8d-4ceb-9849-2dcb4aa7de85` (not opened by me — no live test, per brief).

## Roles by player count

The Crossfire chart with its three decoy kinds (Decoy / Red Decoy / Blue Decoy) collapsed into the single
**Wet Blanket** and any spare decoy slot becoming a **Camper**. Counsellor = VIP, Lifeguard = Agent,
Prankster = Assassin, Camper = Bystander. One dict in `gen_water_fight.py` (`ROLE_TABLE`) — trivial to retune.

| players | Counsellor | Lifeguards | Pranksters | Wet Blanket | Campers |
|---|---|---|---|---|---|
| 5 | 1 | 1 | 1 | 1 | 1 |
| 6 | 1 | 1 | 2 | 1 | 1 |
| 7 | 1 | 2 | 2 | 1 | 1 |
| 8 | 1 | 2 | 2 | 1 | 2 |
| 9 | 1 | 3 | 3 | 1 | 1 |
| 10 | 1 | 3 | 3 | 1 | 2 |

Fallbacks that only matter if the roster shrinks below 5 mid-game: 3 = C/L/P, 4 = C/L/P/W. `rolesPreset` carries
5–10; `minPlayers` 5, `maxPlayers` 10. Teams: `camp` (#4EC1D0: counsellor, lifeguard), `pranksters` (#D83232),
`bystanders` (#9AA5B1: camper, wet_blanket). `camper` is the `isDefaultRole` (+ `useDefaultRoles: true`).

**Deviation from the brief:** it said "Pranksters — 2 at 8+". I followed the original chart instead (2 Pranksters
from 6, 3 from 9) because the brief also asked for the setup to be faithful and the chart is what the resolution
order was balanced against. Changing it is one line per row in `ROLE_TABLE`.

## What a round does

1. **Round setup** — `hideRole` everyone; `roleList = shuffle(roleTable[numPlayers])`; `rotated` = the list shifted one
   seat left (`concat(sublist(N-1..N), sublist(0..N-1))`); `roleOf = createDict(players, rotated)`; per-round lists reset.
2. **Prepare deal and pass cards** (repeat numPlayers) — repeatIndex-aligned lists of texts/images for the deal
   ("You were dealt: X — blurb. You pass this card to LEFT") and the pass ("RIGHT passed you their card: Y — blurb.
   Your first card went to LEFT"). Left of seat i = `players[(i+1) mod N]`, right = `players[(i-1) mod N]`.
3. **Deal** (smart parallel, 9 s, private) → **Pass left** (8 s, private). Look, pass, look — as in the rulebook.
4. **Shuffle seat k with neighbours** for k = 0, 3, 6, 9 (each: a prep `emptyAction` + a 3-wide smart-parallel
   private notification; skipped when k ≥ numPlayers): `trio = [players[k-1], players[k], players[k+1]]` (wrapping),
   `trioRoles = shuffleList(listByDictionary(trio, roleOf))`, `roleOf = setCachedObjectFieldsValues(roleOf, trio,
   trioRoles)`; each of the three is told "Your card was shuffled together with A and B. You drew: Z". Sequential, so
   a seat in two groups (seat N-1 at 5 players, seats 0 and N-1 at 7 and 10, seat N-1 at 8) is shuffled twice and
   sees its intermediate card — exactly the rulebook diagrams (dealer = seat 0, then every third player clockwise).
5. **Assign roles** (repeat) — `setRole` from `roleOf` + `showRole` to self; **Role lists** —
   `getPlayersByRole` for the five roles, `blueTeam = counsellor + lifeguards`; a 5-s "Cards are set" card to all.
6. **Camp talk** — `createConversationGroup` for everyone (💦) then a 180-s `createVote` (target_poll,
   `terminationCondition: "time"`, `allowRevoting`, `showResultInRealTime`) whose four targets are the public
   **claim board**: Counsellor / Lifeguard / Camper / No comment — the original's card-orientation claim, changeable
   at any time. It doubles as everyone's countdown. Then `destroyConversationGroups`.
7. **Countdown** (4 s, SQUIRT card) → **Squirt**: `createVote` target_point, actors = targets = players,
   `private: true`, 15 s, `oneClick`; the whole result is cached as `shotVote`.
8. **Resolution in the rulebook's order.** Pass 1 (repeat over players): `lifeguardHits` = everyone hit by a
   Lifeguard (`intersect(getVotersByAnswer(shotVote, p), lifeguards)`). Then `shooters = lifeguards +
   ((pranksters + counsellor) − lifeguardHits)` — unarmed roles never fire, anyone soaked by a Lifeguard drops
   their gun (the Counsellor included). Pass 2 (repeat): `shotList` = everyone hit by a still-armed shooter, and
   an `arrows` dict `{shooter: [target]}` built with `setCachedObjectFieldsValues` (only for landed shots).
9. **Outcome** — `wetWin` (Wet Blanket ∈ shotList) > `redWin` (Counsellor ∈ shotList) > `blueWin`; `safeCampers`
   = campers − shotList; names pre-formatted with a "nobody" fallback; header/body/image chosen by nested ifElse.
10. **Reveal** — `showRole` all → `drawArrows` (6 s, skipped if no shot landed) → "The shootout" card
    (Lifeguards soaked / Pranksters knocked out / soaked in total) → outcome card → `updateScore` ×4 (wet +2 /
    pranksters +2 / blueTeam +2 / safeCampers +1, each `skipCondition`-gated) → winner `animateBox` → 3-s pause,
    `currentMinScore` → **Play again?** (Emeralds host vote) → **Reset scores** → **End round** (`hideRole`,
    `checkWinCondition`) → **Change players** (both spectator flags, empty).

Scoring: Wet Blanket soaked by anyone → Wet Blanket +2, nobody else (brief: "they win alone"). Else Counsellor
soaked → every Prankster +2 (the knocked-out one too — team win, as in the original). Else Counsellor + Lifeguards
+2. Dry Campers +1 unless the Wet Blanket won (original Bystander "wins if not shot" → a small survival point).

## Deviations / things I could not verify without a call (please read)

1. **`terminationCondition: "time"` on the 180-s claim vote** — evil_santa (prod) uses it on a `target_point` vote;
   I use it on `target_poll` with `allowRevoting`. If it turns out to end early (e.g. once everyone has clicked), the
   talk phase gets cut short: fallback is a host-only one-target vote "START THE WATER FIGHT" with the same duration
   (then the claim board goes). Also unverified: that the live results of a `target_poll` show *who* claimed what
   (avatars on the options) rather than just counts — if only counts show, the claim board is much weaker and I'd
   swap it for four `showFakeRole` buttons… which don't exist, so probably a `createVote` per player is still the
   least-bad option. Note there is no host early-end during the 3 minutes (the sand timer just runs).
2. **`setCachedObjectFieldsValues` returns the updated dict** (assigned back to `roleOf` / `arrows`) — the
   plural form is only used by blank_in_four_words/caption_contraption/trivia, always assigned back the same way.
   `listByDictionary(trio, roleOf)` maps player ids → roles (coalition uses it on strings). `createDict(players,
   rotated)` with a cached key list is the Airlock/Party Crasher shape.
3. **`getVotersByAnswer(shotVote, p)` on a `private` target_point vote with `actors = targets = players`** —
   the selector is proven (Contrarian, Airlock) but on non-private votes. `getPlayerVoice` was avoided entirely.
   A player who never votes simply fires no shot; there is no random-shot `postHandler` (random friendly fire would
   be worse than a missed shot).
4. **Self-targeting** is not blocked (one vote for everyone → `targets: players` includes yourself). The prompt says
   "one other player". A Counsellor who shoots themself loses; anyone else wastes a shot.
5. **`drawArrows` with a multi-key dict and `duration: 6`** — shipped games (Spy Noir, Knockout) draw one arrow with
   `duration: 1`; the dict shape is the same. Skipped when `arrows` has no keys.
6. **`showRole` self-to-self inside the assign repeat** (`from: [p], to: [p]`) so each player sees their final role
   on their own camera. If the engine already does this on `setRole`, it is a no-op. Intermediate roles (deal, pass,
   shuffles) are notifications only, never `setRole` — so the camera can't leak a stale role.
7. **Seat order = `allPlayers()` order**, laid out with `changeLayout ANNULUS` (the Mafia ring). Even if the ring
   doesn't match that order visually, every card names the neighbour explicitly ("pass to X", "X passed you", "shuffled
   with A and B"), so nobody needs to know the seating.
8. **The claim-board icons are the role PNGs** (600×600) where the standard kit uses SVG icons; "No comment" uses
   the standard dislike SVG. If the PNGs render too heavy in the option chips, swap to `LIKE`/`DISLIKE`.
9. `createConversationGroup` for all players / `private: false` is purely what the brief asked (💦 indicator); if it
   changes anyone's audio routing on staging, delete the two actions in "Camp talk".
10. **Spectators see every notification**, so a spectator sees everyone's deal/pass/shuffle cards (engine behaviour,
    same as Party Crasher/Expired).
11. The Crossfire rulebook PDF only prints the Agent card; Bystander = "win if not shot" and VIP = armed are from
    memory of the cards, and the brief's Wet Blanket definition ("wins if shot, wins alone") replaces the three
    decoy variants. Sniper Mode and the special roles (Enforcer, Bodyguard, Bomber…) are not built.
12. `rolesPreset` (5–10) and `useDefaultRoles: true` are both present (Party Crasher shape); the round re-assigns
    every role anyway.
13. The pre-created staging copy carried Party Crasher's storefront copy; the describe PATCH replaced
    name/banner/description/rules/tags/url. `testData` left as is.

Inherited from Party Crasher (still unverified — nothing in waves 1–2 has been play-tested): smart-parallel private
notifications with `to = createList(players[spaIndex])` reading spaIndex-aligned lists; `getPlayersByRole` right
after `setRole`; the hoisted tutorial mixVote / Emeralds play-again forms; `currentMinScore` granted to joiners.

## Standard kit / hoisting

- Tutorial: hoisted enigma mixVote (`tutorialTitle`, `everybodyNobodyTargets/Options`, `whoNeedsTutorial`), no
  colour overrides; 6 learner notifications + `tutorial:false`.
- Play-again: Emeralds vote with `playAgainTitle` / `wouldYouLikeTo` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; `playAgain`/`reset` saveValueInCache literals kept (parity). No widget, so no
  remove/restore around it.
- PostGame: Emeralds winner notification with `winnerHeaderFmt` + `winsWord`/`shareWinWord`; `endClip`
  (`startClip` in "First round"). `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`.
- 59 strings keys (no orphans): image vars `bannerImg`/`wallpaperImg`/`squirtImg`, the read-only dicts `roleNames` /
  `roleBlurbs` / `roleImgs` (role id → display name / blurb / image alias, read with `getCachedObjectValue` and
  dotted refs like `roleImgs.camper`), every card/vote copy, `claimTargets`/`claimOptions`, the 💦 indicator,
  `nobodyWord`. Nothing in strings is ever written; round state lives in `roleList`/`rotated`/`roleOf`/`trio`… .
  `visualSettings` = pale water `#E6F5FF` / navy `#0B3D5C` / sun `#FFB300`; zero per-action colours.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`,
  `setRole camper`, score ← `currentMinScore` cached at Reveal, `showScore`, `changeLayout ANNULUS`);
  `turnPlayerToSpectatorActions` (players/numPlayers, `changeLayout`); flags on the trailing empty "Change players"
  group, so the roster only changes between rounds — the next round's `roleTable[numPlayers]` picks it up.

## Pre-"done" audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), the scramble cards (they ARE the mechanic),
  one "cards are set", countdown, two result cards, winner.
- feedback_animatebox_empty_list → ✓ `winners` is wetBlanket (1) / pranksters (≥1) / blueTeam (≥1) — never empty.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no cards.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → ✓ camp #4EC1D0 (blue side), pranksters #D83232 (red side).
- feedback_game_naming → ✓ rethemed to Water Fight; own copy, own art; no Crossfire/Specter Ops text or names.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome; `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ startClip in First round, endClip in postGame.
- feedback_card_game_required_setup / card_widget_defaults / getcardfield → N-A no cards, no widget, no hands.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score, role, lists, layout; no cards to deal; joiners get a role next round.
- feedback_no_parallel_for_action_loops → N-A no action loops.
- feedback_parallel_block_patterns → ✓ every smart-parallel block only reads spaIndex-aligned lists, writes nothing;
  the 3-wide shuffle blocks carry their skip per action, not on the stage.
- feedback_voteresult_shape → ✓ no `voteResult.0` unwrapping anywhere; the shot vote is read through `getVotersByAnswer`.
- feedback_cache_repeated_subexpressions → ✓ `notWet`, `shootersOfP`, per-name vars hoisted (validator 0 warnings).
- describe: five keys, "Water Fight Overview", `5-10` both fields, `5 mins/round` = `timePerRound 5`, fixed section
  names, `icon.png`, no `<b>` → ✓.
- staging upload → ✓ open API PATCH, round-trip verified. No memory note written (deliverables are the files above).

## How to play-test it (Ankit)

1. ptr → New call → "Water Fight" → 5+ players (bots fine) → Start. Expect the pale-blue/navy/yellow welcome with the
   banner, cameras in a ring, then the host's tutorial mixVote; run the tutorial once to read the 6 cards.
2. Scramble: everyone gets a private "Your first card" (role + blurb + "you pass this to X"), then "Pass to the left!"
   naming who passed to you, then 2–4 "Shuffle with your neighbours" cards to three players each (at 5 players the
   last seat gets two). Check the names on the cards agree with each other (A's "pass to B" ↔ B's "A passed you").
3. After "Cards are set", each camera should show its owner's final role to that owner only; the 3-minute claim
   vote appears for everyone with the four options — click around and confirm claims can be changed and that
   others can see who claims what (see deviation 1). Confirm the vote runs the full 3 minutes.
4. "3... 2... 1..." then the private 15-s target vote. Have a Lifeguard shoot a Prankster and that Prankster shoot the
   Counsellor: the Counsellor must stay dry (Lifeguard first). Have the Counsellor shoot the Wet Blanket: Wet Blanket
   +2, nobody else. Then check arrows are drawn shooter → target for the landed shots only.
5. Reveal: all roles shown on cameras, "The shootout" card lists Lifeguard hits / knocked-out Pranksters / everyone
   soaked, the outcome card names the winners, scores update (+2 / +1 campers), winner animation.
6. Host "Keep scores" → round 2 re-deals with a fresh scramble; "Reset scores" zeroes; "I'M SO DONE" ends with the
   winner/share-the-win banner. Have a spectator join between rounds: they arrive as a Camper on the lowest score
   and get a role card next round; roles are hidden again at "End round".
