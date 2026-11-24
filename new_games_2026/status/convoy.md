# Convoy — build status (2026-09-20)
Retheme of Loot (Reiner Knizia). 2–8 players, ~20 min. Delivery trucks worth $2–$8 go down the road; rival crews in four colours hijack them; bosses and the police chief trump the stacks; ownership settles at the start of each player's turn. Most banked cargo money wins, minus the trucks left in your hand.
## Where it is
| thing | value |
|---|---|
| staging setup | `d908be1c-be4d-4476-9458-30f8a02dc063` on `https://ptr.ludio.gg` (name **Convoy**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `1625a51f-353a-4111-a180-66cddb755ccb`, `script.name` = `convoy_cards` (`GET /api/deck` had no row → POSTed once, 201, single row on read-back; future updates must PATCH this id) |
| game JSON | `game_jsons/convoy.json` — **0 errors / 0 warnings** (template baseline `game_jsons/seed_round.json`: 0 / 0) |
| describe | `game_jsons/convoy_describe.json` — 0 errors; tags `card game`, `strategic`, `set collection`; url `dist_cards`; Duration "20 mins" = `time: 20` |
| cards | `game_jsons/convoy_cards.json` — 80 cards (78 playing cards + 2 button cards), one set `all`, 0 errors |
| generators | `scripts/convoy/gen_convoy_images.py` (Pillow art + Cloudinary upload, `--verify` sha1-checks live URLs, writes a contact sheet), `gen_convoy_cards.py`, `gen_convoy.py` (game JSON), `push_staging.py` (deck GET→POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only) |
| assets | Cloudinary `images/zee_games/convoy/` — `banner.png` (1080², no text), `wallpaper.png` (1600×900), `board.png` (widget background), `cardback.png`, `truck_2..truck_8.png` (one face per cargo value), `crew_<colour>_<1-4>.png` ×16, `boss_<colour>.png` ×4, `chief.png`, `btn_play.png`, `btn_discard.png`, `driver.png` (row-label cell), `empty_truck.png` / `empty_atk.png` (empty-cell art), `blank.png`. All 38 version-less URLs sha1-verified against local bytes. Map in `scripts/convoy/convoy_images.json`. |
Play: `https://ptr.ludio.gg/?setup=d908be1c-be4d-4476-9458-30f8a02dc063` (not opened by me — no live test, per brief).
## Deck distribution (`convoy_cards`, set `all`)
Loot's exact distribution, 78 cards, cargo total 100:
- **25 delivery trucks** — `truck_1..truck_25`, values 2×5, 3×6, 4×5, 5×5, 6×2, 7×1, 8×1 (`type: truck`, `suit: truck`, `value`, `weight` = value).
- **48 rival crews** — `<colour>_1..<colour>_12` for red / blue / green / yellow, strengths 1×2, 2×4, 3×4, 4×2 per colour (`type: crew`, `suit: <colour>`, `strength`).
- **4 bosses** — `boss_<colour>` (`type: boss`, `strength: 5`, trump).
- **1 police chief** — `chief` (`type: chief`, `suit: police`, trump, defends the owner's own truck).
- **2 button cards** — `btn_play`, `btn_discard` (live in the control row, Seed Round / Oxygen pattern).
Hands sort by `weight`: trucks by value, then crews by colour and strength, then the boss of that colour, then the chief. Every name is unique so `playableInclude.cards` / `moveCards.cardNames` are unambiguous.
## Board model
Central widget, **7 columns × (numPlayers + 1) rows**, `ratio "0.72"`, background `board`, rebuilt at the start of every game (Seed Round pattern — a roster change at the loop boundary gets its own row):
- **Row 0 — control**: `deck` (face-down draw pile, counter, label "Draw pile"), `discard` (face-up, counter, "Discards"), two blanks, `btn_play`, `btn_discard` (each holds one face-up button card), blank.
- **Rows 1+ — one road row per player**: `row_<i>` (steering-wheel art, label = player name) + three lanes, each lane = `trk_<i>_<k>` (the truck card, face-up, value visible) and `atk_<i>_<k>` (the stack of crews / boss / chief played against it, counter on, `enlargeOnHover`; its **label is the current leader**: "Unchallenged", "Bo leads: Red 5", "Tied at 3", "Bo: Red BOSS", "Ann: POLICE CHIEF"). All 8 × 7 decks are created once in `beforeLoopActions`; the widget shows `sublist(allWidgetDecks, 0, 7 + 7·numPlayers)`.
- **Hands**: real hands (`dealDeck` 6, sorted by `weight`), `showAllPlayersHands` after the deal, transparent `setImagesRow` 140.
- **Banked trucks** = each player's face-down **videobox deck** with counter (the original's face-down pile); **score = banked cargo money** (`showScore`, order highest).
- **Per-truck state** lives in flat cache dicts keyed by slot `"<row>_<k>"` and `"<row>_<k>_<colour>"`: `tVal` (cargo, 0 = empty lane), `atkBy` (colour → player id or ""), `atkStr` (colour → strength sum), `trumpSeq` (colour → sequence number of the boss, 0 = none), `chiefSeq` (slot → sequence of the chief); `seq` is a global counter so "the latest boss/chief wins" is a `maxValue` + `indexOf` over five numbers. `deckSlot` maps every trk/atk deck name back to its slot key, `slotRow` maps a slot key to its row.
## What was built
**Game flow** (one gameLoop iteration = one full game):
1. *First iteration only*: Tutorial (5 cards) → Start recording.
2. *Every game*: Setup board → Reset scores (only after a "Reset scores" vote) → New game (state dicts re-created, shuffle, deal 6, `showAllPlayersHands`) → Label road rows → 5-s "Convoy N — X takes the first turn" card.
3. *Turn loop* (`[]` nested loop, 14 groups):
   - **Turn setup** (per-turn vars, camera highlight) → **Collect trucks** (repeat 3·numPlayers over every lane: compute the lane's leader — trump present → whoever played the latest boss/chief (chief → owner); no attackers → owner; sole strongest colour → that colour's player; tie → nobody — and if the leader is the current player: truck → their videobox face-down, attack pile → discard, `updateScore += value`, state cleared, label cleared, one line collected) → **Capture report** (4-s card listing what they collected; skipped when nothing was) → **Scan the road** (repeat over every lane: per colour, may the current player attack here — their colour already here, or an unused colour while they have no colour here; may their boss go here — their colour already here; may the chief go here — their own truck; first free lane in their own row; clickable target lists per colour / boss / chief, each lane contributing both its truck and its attack cell) → **Turn options** (`legalNames` = concat of the name groups that are legal → `playableNames = intersect(handNames, legalNames)`; `canDraw` = pile not empty; `canDiscard` = pile empty and a non-truck in hand; `clickDecks` ⊂ [deck, btn_play, btn_discard]; `passStreak`) → **Choose action** (SCWD, 25 s, default draw → play → discard) → **Pass** (3-s card when there is no legal move) → **Draw** (`dealDeck` 1) → **Play a card** (`playCards` with `playableInclude.cards = legalNames` into the `played` staging deck, `playOneRandomCard`, 30 s; reads type / suit / value / strength / label via `getCardField`) → **Send out a truck** (`played` → first free `trk_` lane, `tVal` set, label "Unchallenged") → **Pick a truck** (SCWD over the legal targets for that crew colour / boss / chief, 20 s, default the first; `deckSlot` → slot key; `atkBy`/`atkStr`/`trumpSeq`/`chiefSeq` updated; `played` → that `atk_` pile; leader recomputed and the pile relabelled) → **Discard** (`playCards` with `playableExclude.cards = truckNames` straight into `discard`, 20 s) → **Turn summary** (3-s card for plays and discards only: "Bo attacks Ann's $6 truck with a Red crew of strength 3. / Now: Bo leads: Red 5."; draws are silent apart from the sound) → **Advance** (loop ends when the pile is empty and the current player's hand is empty, or on the safety cap, or after a full round of passes).
4. *Game over*: 5-s "Last delivery!" / "The roads close!" card → Clear the road (repeat 24: trucks and piles → discard, labels cleared) → Trucks left in hand (repeat numPlayers: `updateScore −Σ value` of the hand, one line per player with their final money, hand `recallCards` → deck, videobox → deck) → Final accounts (12-s card + winner `animateBox` + clap; discard → deck).
5. Emeralds host vote (Reset / Keep / I'M SO DONE) with `removeWidget`/`restoreWidget`; `currentMinScore`, round++, starter rotates; `checkWinCondition` on "End round"; empty "Change players" group with both spectator flags.
**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (validator-approved hoisted form, `"Everybody!"` literal in svc) → 5-card "Tutorial" group ending in `tutorial:false`; play-again vote and postGame winner notification via the hoisted Emeralds form (`I'M SO DONE` / `Reset scores` literals kept); `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` in `beforeLoopActions`; `visualSettings` (`#2b2f3a` / `#f4f1e8` / `#f0c430`), zero per-action colours; 70 keys in `strings.Default` (all copy, `bannerImg`/`wallpaperImg`, vote targets + options, post-game copy, deck labels, `colourNames` / `colourNames5` display lists). No content bank (the brief says none).
**Spectators** (roster open): `turnSpectatorToPlayerActions` = `newPlayer ← waitingSpectator`, players/numPlayers via `allPlayers`, `setRole player`, score ← `currentMinScore`, `showScore`, `createVideoboxDecks` rebuilt, `changeLayout`; `turnPlayerToSpectatorActions` = players/numPlayers, videobox decks, layout. Transitions fire only at the end-of-loop group, after hands, road and banks have all gone back into the deck (so re-creating the videobox decks loses nothing); the next "Setup board" rebuilds the widget with a row per current player and "Label road rows" renames them.
## Deviations from the brief / original, and things I could not verify
1. **Three lanes per player** (`SLOTS = 3`): a player with three trucks on the road cannot play a fourth until one is collected (trucks are then simply not in `legalNames`). The original has no limit; in practice an unattacked truck banks at your next turn, so only attacked trucks linger. `SLOTS` is one constant (columns = 1 + 2·SLOTS; 8 players × 3 lanes already makes a 9 × 7 grid, the same size as Seed Round's maximum).
2. **Team option not built** (the brief said only if cheap): partnership play needs a host team-pick, "first partner checks captures", colour-sharing between partners and pooled scoring — not cheap. Everyone plays solo, 2–8.
3. **Crew strengths ARE numbers on the cards** (1–4) and the boss / chief are "trump" rather than strength-5 cards: the brief lists bosses as strength 5, but the original's captain beats every skull total and the last captain/admiral played wins, so a numeric 5 would be wrong once a colour reaches 5+. Implemented as the original: trump beats every stack, latest trump wins (`seq`).
4. **Game end also triggers when the current player's hand is empty at the end of their turn with an empty pile** even if they only passed (the original says "played his last card"); the alternative was an endless pass loop. A full round of passes (`passStreak ≥ numPlayers`) or 220 turns (`TURN_CAP`) also ends the game ("The roads close!"), treated like the deck running out.
5. **Discarding** (pile empty) goes through a second `playCards` straight into the `discard` widget deck with `playableExclude.cards = truckNames`; the summary card names the discarded card.
6. **Draws are not announced** beyond the draw sound and the pile counter; plays and discards get a 3-s summary card; captures get a 4-s card at the start of the collecting player's turn (the only place the money movement is spelled out).
7. **AFK defaults**: action → draw when possible, else play, else discard (25 s, 1 s if disconnected); card → `playOneRandomCard` among the legal names (30 s); target → the first legal lane (20 s); discard → random non-truck (20 s).
8. **Hands open by default** (`showAllPlayersHands`) plus a 140-px transparent `setImagesRow`: the validator reads the computed widget `dimensions` as 0 rows and wants both. Hands stay private to their owner (the action only opens the hand UI).
9. **Widget `[numPlayers+1, 7]` with `ratio "0.72"`** and `LAYOUT_PERCENT = 55`; untested visually; both are one-line constants in `gen_convoy.py`.
10. **The attack pile shows only its top card** (the last card moved in); the stack's composition is summarised by the label and the summary cards. The truck stays visible in its own cell so its value is never hidden.
11. **`getPlayerScore(playerId)`** drives the final-accounts lines (Seed Round uses it the same way; on prod only Ankit's Trivia does).
**Engine assumptions still unverified (waves 1–3 ones inherited via Seed Round / Oxygen, re-listed per the wave-4 brief):**
- `createGenericCardWidget` called again on every game with **computed `dimensions`** and a **cached deck list** built by `sublist`.
- `setDeckLabel` with a **cached/computed deck name** and a `""` label to clear; `enlargeOnHover` on a deck that also has `counter`; `emptyImage` aliases on empty cells.
- `selectCentralWidgetDeck` with `decks` and `defaultSelect` both **cached**; `getCachedObjectValue(lastActionResult, currentPlayer, defaultValue: cached default)`; `equals(clickedDeck, "deck")` string compare on the result.
- `playCards` with **`playableInclude.cards` from a cached list** that also contains names not in the hand (Euchre ships a cached whitelist built the same way) and `playableExclude.cards` from a cached list; `playOneRandomCard` choosing only among the whitelisted cards; `target: "played"` staging deck then `moveCards` on to the real cell; `getCardField` on `lastActionResult.cards.0` for the custom fields `type` / `value` / `strength` / `label`.
- `getObjectFieldList(playerHand(p), "name")` returning card names (Seed Round reads `suit` the same way) and `intersect` on it; `getObjectFieldList(playerHand(p), "value")` → `sumAllElementsList` for the hand penalty.
- `concat(list1, list2)` on cached / preset lists (442 prod uses, mostly `list1`/`list2`); `createItemList(4, [])` / `createItemList(4, false)` as dict values; `createDict` over the 96-key `slotColourKeys` list.
- `maxValue` + `indexOf` over a `createList` of ints to find the leading colour; `selectElement` on a 5-list with that index (always in range: the max is in the list).
- `moveCards` deck → `videobox_<player>` with `facedown: true` (Expired does it with `cardNames`; here the truck cell holds exactly one card so no `cardNames`); `moveCards` with no `qnt` moving a whole attack pile into `discard`; `recallCards` with a computed single-player `targets` list and `preset deck`.
- `createVideoboxDecks` face-down with `counter: true` (Expired pattern) rebuilt in the spectator transitions (Oxygen pattern).
- `dealDeck` carrying `sounds.list`; `updateScore` with `score: 0` in the Reset-scores group (runs only after a vote, never at start).
- `isAnnounceOnly` is **not** used anywhere.
## Procedural notes
- Same environment as waves 1–3: Pillow only in `/usr/bin/python3`; every script written with Write and run by absolute path; `echo "-----"` not `echo =====`.
- Validator nits pre-empted on the first run: `add(x, 1)` → `inc`, a `getCachedValue` wrapper inside an `ifElse` condition → `type: cached`. A custom cross-reference pass (`scratchpad/xref.py`) confirmed every cached read is defined (strings / svc / engine free var), no strings key is ever written, no unused strings and every image alias is referenced.
- The staging setup arrived as "Convoy (WIP)" (a Seed Round copy with Seed Round's banner/tags/rules); the describe PATCH renamed it to "Convoy" and replaced banner/description/rules/tags/url.
## Pre-"done" design audit
- feedback_notifications_sparingly → ✓ — welcome, tutorial, 5-s game start, capture card only when something was collected, 3-s summary only for plays/discards (draws silent), 3-s pass card (rare), game-over card, one 12-s final-accounts card.
- feedback_animatebox_empty_list → ✓ — `getPlayersWithMaxScore` is never empty with ≥ 1 player.
- feedback_showscore_usage → ✓ — once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ — `playable: availableCards` + `playableInclude.cards` (legal names) for plays, `playableExclude.cards` (trucks) for discards.
- feedback_adapted_game_win_condition → ✓ — `getPlayersWithMaxScore` + `playAgain` gate; one game per loop iteration triggers the host vote.
- feedback_default_team_colors / game_naming → N-A / ✓ (rethemed "Convoy", own crews/bosses/chief, own art, own copy — no publisher text or card names).
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the game.
- feedback_card_game_required_setup → ✓ — every widget deck `public: true`, `changeLayout VERTICAL 55%`, `playCards` carries a `notification`, card-player avatar.
- feedback_card_widget_defaults → deliberate — own asphalt board instead of wood (road theme).
- feedback_getcardfield_vs_getobjectfield → ✓ — `getCardField` only inside the two `playCards` svcs; `getObjectFieldList` on `playerHand` objects elsewhere.
- feedback_card_json_required_fields / card_sets_format → ✓ — validator-clean, dict sets, unique names, `type`+`suit` on every card.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only, widget hidden around it.
- feedback_spectator_to_player_checklist → ✓ — score, role, lists, videobox decks, layout; hands/rows/dicts rebuilt at the next game start; both flags on the end-of-loop group.
- feedback_no_parallel_for_action_loops → ✓ — bare `[]` loop with `isActionLoop` set in the last group.
- feedback_posthandlers_and_duration → ✓ — `playOneRandomCard` on both timed `playCards`; every SCWD/playCards duration is the `allConnectedUsers` ifElse.
- feedback_widget_hide_around_votes → ✓ — removeWidget / restoreWidget around the play-again vote; no other votes in the loop.
- feedback_select_central_widget_deck_result → ✓ — `getCachedObjectValue(lastActionResult, currentPlayer, default)`.
- feedback_cache_repeated_subexpressions → ✓ — validator-clean; the lane-state block is one generator function reused in two groups.
- feedback_deck_vs_hand_movement → ✓ — deck→hand only via `dealDeck`, hand→deck only via `recallCards`, deck→deck via `moveCards`.
- describe: required fields, fixed section names, no `<b>`, `icon.png`, square text-free banner → ✓.
- reference_<game>_setup memory → N-A — this status file is the record (brief's deliverable list); no memory note written.
## How to play-test it (6 lines)
1. Open the staging setup with 3+ players (or bots); accept the tutorial once and check the 5 cards read well and do not replay on game 2.
2. Game start: the widget shows the control row (Draw pile / Discards / Play / Discard) over one labelled row per player with three empty lanes each ("EMPTY LANE" / "NO ATTACKERS" art); every hand has 6 cards sorted trucks-then-colours; scores read 0.
3. First turns: click the draw pile — your hand grows by one, no card appears; click Play and pick a truck — it lands in your first lane with "Unchallenged" on the pile beside it; at the start of your NEXT turn a "X collects" card fires, the truck moves to your camera pile (counter 1) and your score rises by its value.
4. Attacks: play a crew on someone's truck — the target prompt should only offer lanes with trucks; the pile shows the crew, its label reads "You leads: Red 3"; have a second player attack the same truck: they must NOT be offered Red crews for it (only unused colours), the label should switch to whoever is stronger or "Tied at N"; on the leader's next turn start they should collect it and the crews should land in Discards. Check the owner can attack their own truck and that a boss is only offered where you already have that colour, the chief only on your own trucks, and that the later trump wins.
5. Let timers run out and confirm the defaults (draw / random legal card / first lane); fill all three lanes and confirm trucks disappear from the playable cards; empty the pile and confirm Discard becomes available and draws are gone.
6. Run the pile out and empty a hand: "Last delivery!", road trucks go to Discards, the Final accounts card lists each player (with "−$N for trucks left in hand" where relevant), the leader gets the winner animation; then the Reset / Keep / I'M SO DONE vote — Keep should carry money into a fresh deal, Reset should zero everyone, and a spectator joining at that boundary should get their own row and camera pile next game.

## Rework (2026-10-05, Ankit's play-test; on staging, awaiting his test)

Supersedes the control row, per-player road rows, leader labels, the action SCWD and the play-again vote above.

- Board: nine shared slots, widget [3,6] of [trk_k, atk_k] pairs, built once. slotOwner[k] = who played the truck; trk label = owner name (cleared on collection). atk piles inspectDeck, no labels: a summary card on top (createCard name sum_k, cardText 'Ann 🔴 5, Bo 🔵 BOSS, Cy 👮 CHIEF' - Super Dark's comma join), the old one moved to trash first (sumOn flag).
- Turn = ONE playCards: act_draw / act_discard (deck set actions, type action) dealt to the current player each turn, playableInclude = legal plays + DRAW (pile not empty) or DISCARD (pile empty); recalled at Turn end. DISCARD then opens the second playCards (excludes trucks + actions). Attack target = SCWD on the truck decks only.
- Effects (gen_convoy_media.py): collect = cash register + delivery-van Lottie on the collector's camera (capture lines go to the log, announce-only); boss = evil laugh + mob-boss Lottie; chief = siren + police-car Lottie. Turn summary is announce-only and silent.
- Trucks: Fluent Emoji delivery truck + big $N only. Dispatcher colour #9a6a00. One game: End game sets playAgain False.
- safe_name(): names of possibly-empty owner/attacker ids go through getPlayerNamesByIds(list) (ifElse is eager).
- Validator 0/0; xref: every cached read defined. Unverified: createCard summary landing on top of the pile; announce-only notifications as the turn log.

## Second pass (2026-10-05; on staging)

- 3-6 players. Hand strip = the board image (cardHandBackgroundImage). Every card enlargeOnHover. Crew cards = colour + ninja heads + a big number only.
- Attack (crews): drawArrows attacker -> truck owner (skipped on your own truck), then soundboard.attack_<colour> + animateBox attack_<colour> (JITB's boxing-gloves Lottie hue-shifted per colour, gen_convoy_media.py; CC0 punch / woosh / ninja jump / chop).
- Summary card: black with white text; colour hearts (the green circle did not render).
- Start of turn: Spot captures highlights each truck + pile you are about to win in gold, Capture sting plays the 3.5 s drum roll (waitForSoundEnd), then Collect trucks moves them (and clears the highlights) and the cash register + van play.
- Deck milestones: one notification at half the starting draw pile, one at 10 cards left.
- End-game penalty: only trucks (their value field) count against you; crews, bosses and the chief in hand cost nothing (as in Loot).

## 2026-10-05 (round 3, Ankit play-test) — on staging, read-back match
- Attack arrow 3 s -> 1 s. Capture build-up: the drum roll is replaced by a 2 s passing truck (Freesound 663235,
  CC0, cut 0.9-2.9 s). Attack sounds rebuilt louder (-14 LUFS): a war cry (Freesound 521832) + a punch per colour
  (390462 / 380616 / 524956 / 244513). gen_convoy_media.py BUILT dict, `[alias ...]` rebuilds only those.
- No videobox decks any more: a collected truck goes to the hidden discard (its value is already in the score).

## 2026-10-05 (round 4) — on staging, read-back match
- Six truck slots (N_SLOTS 6, widget [2,6]); increaseHandHeight + image row 230 for bigger cards. Rulebook: six
  slots, and no more "banked trucks stack on your camera".

## 2026-10-05 (round 5) — staging: tutorial card 2 + 5 and the rulebook now say the game ends only when the draw
  pile is empty AND a player's hand is empty, and that DISCARD (pile empty only; crews/bosses/chief, never trucks)
  is how you empty your hand. Card 5 is 24 s now.

## 2026-10-05 — ON PRODUCTION (Ankit's call): `1a26ae96-5a5e-4e63-8ccd-d50f56939e76`
- Deck promoted first (same id), then the setup via the admin prod button; tagged "new"; raw + describe read back
  identical. Future edits: PATCH the prod id (deck + setup), never the prod button again.
