# Jack in the Box — build status (2026-09-20)

Retheme of Exploding Kittens (draw-and-die, last player standing). 2–5 players, ~15 min, tags `card game,
player elimination, push your luck`. A toy box holds numPlayers−1 Springs; play cards, then click DRAW; draw a
Spring and the jack pops out — you are out unless you hold a Lock, which shuts the box and lets you secretly
slip the Spring back in. Built from Switcheroo (deck, hands, face-down draw pile, standard kit, hoisting,
spectator transitions) + Hostile Takeover (reaction windows, elimination, rematch), plus Grunt's single
pass-card pattern for the DRAW click.

## Where it is

| | |
|---|---|
| Staging setup | `e1a4b9fd-5acc-43a9-b1e5-ce533c0b4d1d` on https://ptr.ludio.gg — name now **Jack in the Box** (was "Jack in the Box (WIP)", a Switcheroo copy). Raw + describe PATCHed, re-GET byte-equal to local. |
| Deck | **`31bea47d-f488-4a75-be5b-54d8b2e5f813`**, `script.name` = `jack_in_the_box_cards` — no row existed (`GET /api/deck` checked first), so one `POST` (201); read-back equals `game_jsons/jack_in_the_box_cards.json`; exactly one row with that name. Future updates must PATCH this id. |
| Game JSON | `game_jsons/jack_in_the_box.json` — **0 errors / 0 warnings** (templates: switcheroo 0/0, hostile_takeover 0/0) |
| Cards JSON | `game_jsons/jack_in_the_box_cards.json` — 0 / 0 (57 cards: sets `main` 46, `springs` 4, `locks` 6, `pass` 1) |
| Describe | `game_jsons/jack_in_the_box_describe.json` — 0 / 0; url `dist_cards`; Duration `15 mins` = `time: 15` |
| Generators | `scripts/jack_in_the_box/gen_jack_in_the_box_images.py` (Pillow art + Cloudinary upload + sha1 read-back + contact sheet, run with `/usr/bin/python3`), `gen_jack_in_the_box_cards.py`, `gen_jack_in_the_box.py`, `push_staging.py` (snapshot → deck POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only; snapshots in `staging_snapshots/`) |
| Content bank | none needed |
| Assets | Cloudinary `images/zee_games/jack_in_the_box/`: `banner.png` (1080², the jack popping out of a red box between a Nope and a Lock card, no text), `wallpaper.png` (1600×900 cream polka dots with faint boxes), `cardback.png`, 13 faces `spring / lock / nope / attack / skip / favour / shuffle / peek / teddy / robot / duck / dino / rocket.png` and `draw.png` (the pass card), all 500×750. 17 uploads, version-less URLs, bytes sha1-verified against the live URL. Map in `scripts/jack_in_the_box/jack_in_the_box_images.json`; contact sheet at `scripts/jack_in_the_box/out/_contact.png` (looked at). |

Play: `https://ptr.ludio.gg/?setup=e1a4b9fd-5acc-43a9-b1e5-ce533c0b4d1d` (not opened by me — no live test, per brief).

## The deck (56 playing cards + DRAW)

| card | copies | does |
|---|---|---|
| Spring | 4 in the set, **numPlayers − 1 in the box** | drawn = out, unless a Lock is held |
| Lock | 6 — 1 dealt to each player, spares back in the box: 2 at 2–4 players, 1 at 5 | auto-played when a Spring is drawn; then a position vote |
| Nope | 5 | played only from the NOPE / YUP windows |
| Attack | 4 | turn ends without drawing; next player owes 2 turns (under attack: your remaining turns + 2) |
| Skip | 4 | ends one turn without drawing |
| Favour | 4 | target picks a card to hand over |
| Shuffle | 4 | shuffles the box |
| Peek | 5 | private notification: the top 3 cards (images + names) |
| Teddy / Robot / Duck / Dino / Rocket | 4 each | a pair steals a random card from a target |
| DRAW | 1 | the "end your turn" click — dealt to the current player, returned to a hidden bin |

Unique names (`nope_3`, `teddy_2`, `spring_1`, `draw`); `type` = `kind` so `recallCards type:[kind]` pulls the twin of a
pair / the Lock / the Spring / a Nope out of a hand; `weight` sorts hands DRAW, Lock, Nope, actions, toys grouped.

## What a game does (one gameLoop iteration)

1. **Setup board** (first loop only) — widget `[1,2]`: the toy box (face-down custom deck, counter, cardback, label
   "Toy box - N Spring(s) inside") and the discard pile ("Played cards").
2. **Rematch reset** (loop > 0) — `makeAllPlayersAlive`, every hand + every side deck back to the box, then
   `moveCards cardType` sorts Springs → `spring_pool`, Locks → `lock_pool`, DRAW → `pass_bin`.
3. **New game** — shuffle, deal 7 + 1 Lock, `min(2, 6−n)` Locks and `n−1` Springs into the box, shuffle;
   secondScore 8 for all; `alive`; starter rotates with `gameNum`; 6-s banner; `startClip`.
4. **Step loop `[]`** — one iteration = one card played OR one draw (so "play any number of cards" needs no
   second loop level):
   - *Step start* — `successor = nextPlayer(alive, current)`, the DRAW card is dealt to the current player if
     not already in hand, playable set = action cards ∪ toys held as a pair ∪ DRAW (Nopes and Locks never
     light up), highlight.
   - *Play a card* — `playCards` (30 s / 1 s if disconnected, `playOneCardByName draw` on timeout) onto a hidden
     `played` deck; the card then goes to the discard (or the DRAW card back to `pass_bin`); a toy's twin is
     recalled to the discard too.
   - *Pick a target* (Favour / pair) — `createCardVote` on the other living players (widget stays visible),
     `randomSelectForOneAnswerTargetVote`, arrows.
   - *Who holds a Nope* (repeat over players) → *Nope window* — skipped outright when no other living player
     holds a Nope; otherwise `removeWidget` → 6-s private `target_poll` ["Let it happen", "NOPE!"] to exactly
     those players → `restoreWidget`. One random noper; their Nope is recalled to the discard; the action dies.
   - *Yup window* — same 6-s vote to every other living Nope holder (the noped player included); one Yup
     revives the action. **One level only**; a Yup cannot be noped again.
   - *Resolve* — Attack (`pendingAttack = underAttack ? turnsLeft + 2 : 2`, turn over, no draw), Skip
     (`turnsLeft − 1`), Favour (target's `playCards` face-down to `gift`, dealt to the actor), pair steal
     (`randomElement` of the target's hand names → `recallCards cardNames` → deal), Shuffle, Peek (private
     notification with `images` = kinds of the first 3 cards of the box, padded with the cardback alias).
     An empty target hand posts "Nothing to take" instead.
   - *Draw* — `dealDeck 1`, drawn card = hand diff; `turnsLeft − 1`. *Spring!* → *Lock the box* (Lock →
     discard, Spring → `spring_hold`, position vote, re-insert, "The Spring is back in the box... somewhere") or
     *Boom* (hand → discard, `killPlayers`, box label updated, "X is out").
   - *Step end* — secondScore = cards in hand (DRAW excluded) for the actor and the target; if the turn is over
     the DRAW card is recalled, `current = successor`, `turnsLeft = pendingAttack or 1`; loop while `|alive| > 1`.
5. **Game over** — survivor +1 (main score = games won), winner animation, banner → **Play again vote**
   (Emeralds host vote, widget hidden) → **Reset scores** → **End game** (secondScore → 0, `endClip`,
   `gameNum++`, `currentMinScore`; `checkWinCondition`) → **Change players** (both spectator flags).

## Rules decisions (say-it-out-loud items)

- **Nope window = one vote per played action card**, offered only to the other living players who hold a Nope
  (a `repeat` scans hands each step); no holders → no window, so most plays resolve instantly. Non-voters count
  as "let it happen"; several nopers → one at random plays theirs. **Nope-of-Nope is one level**: a YUP window
  for the remaining Nope holders (the noped player may Yup their own card); a Yup is final. The noped card stays
  in the discard (lost), as in the original.
- **Nope timing**: for Favour / pairs the window opens *after* the target is chosen, so the question reads
  "Alice plays Favour on Bob". The played card is already on the discard pile when the window opens.
- **Stacked Attacks**: the victim's remaining turns include the current one. Owing 2 and attacking on the first
  turn passes 4; on the last turn, 3; a normal Attack passes 2. Skip and Draw each end one owed turn.
- **The DRAW click is a card**: a single `draw` card (Grunt's pass-card pattern) dealt to the current player at
  the start of their turn and recalled to `pass_bin` when the turn ends; playing it draws. It is excluded from
  hand counts, from the pair/steal/favour logic (targets never hold it) and sorts first in the hand.
- **Lock is automatic** when a Spring is drawn (there is never a reason not to play it). The Spring goes back at
  **Top / 2nd from top / 3rd from top / Middle / Bottom** via a private 15-s vote (timeout or disconnected →
  Middle). Implementation: `k` = 0 / 1 / 2 / `stockLen ÷ 2` / `stockLen` (clamped to the box size);
  `moveCards stock → stock_top qnt k` (skipped when k = 0, because `qnt: 0` would mean "all"), then
  `moveCards spring_hold → stock reverseOrder:true` (= on top), then `moveCards stock_top → stock
  reverseOrder:true`. The box counter never changes, so nobody learns the position.
- **Toy pairs steal a random card** (the player clicks one toy, the twin is discarded automatically). The
  three-of-a-kind "name a card" combo and five-different-cards combo are not built (brief: pairs only).
- **Nope cards cannot be played on your own turn** (they only exist as reactions); Locks only against Springs.
- **Peek is read-only**: it lists `getDeckCards(stock)[0..2]` and does not touch the box.
- **AFK / disconnected**: play → DRAW after 30 s (1 s if disconnected); target → random; favour hand-over →
  random card; position → Middle; Nope/Yup → no.
- **Scores**: main score = games won (`getPlayersWithMaxScore` decides the session winner, ties share),
  secondScore = "N cards" in hand. Reset/Keep in the Emeralds vote apply to the games-won tally.
- **Turn order** = `players` order over the living (`nextPlayer(alive, …)`); the starter rotates with `gameNum`.
- The box can never run out: it always holds `|alive| − 1` Springs, so every drawn non-Spring shrinks it until
  only Springs are left. Still, `dealDeck 1` from an empty box would just deal nothing.

## Standard kit / hoisting

- Welcome notification with the host `formatString`; tutorial `createMixVote` in the validator-approved hoisted
  form (Expired/Ballpark/Pickle/Switcheroo), `"Everybody!"` literal in its svc; "Tutorial" group of 5 learner
  cards (toy box, your turn with the DRAW image, the cards with Attack/Favour/Peek images, NOPE, Springs and
  Locks) ending in `tutorial:false`.
- Play-again vote + postGame winner notification from Emeralds (hoisted targets/options; `I'M SO DONE` /
  `Reset scores` literals kept in svc). `showScore` ×2 in `beforeLoopActions`. `winnersInfo.userIds =
  getPlayersWithMaxScore`.
- `strings.Default`: 79 keys — every header/text/prompt/label format, `bannerImg` / `wallpaperImg`, all four
  votes' targets + options (`nopeTargets/Options`, `yupTargets/Options`, `positionTargets/Options`,
  `resetScoresKeepScoresTargets`), `kindNames`, `positionOffsets`, post-game copy. Vote-result comparisons use
  `nopeTargets.1`, `yupTargets.1`, `positionTargets.3/.4`. Deck geometry (`cardKind`, `namesByKind`,
  `actionNames`, `passNames`, `toyKinds`, `cardbackPad`) are mechanical cache vars. `visualSettings` cream/red
  palette `#fbf3e4 / #2a2a3a / #d94a3d` + `increaseHandHeight` + wood `cardHandBackgroundImage`; no per-action
  colours anywhere. No strings key is ever written.
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers, `setRole`,
  score ← `currentMinScore`, both `showScore`s, `changeLayout`); `turnPlayerToSpectatorActions` (`recallCards
  oldPlayer → stock`, lists, `changeLayout`). Transitions fire only at the trailing group, i.e. between games;
  the rematch reset re-sorts a leaver's Springs/Locks and a joiner is dealt in at the next New game.

## Deviations / things I could not verify without a call

Inherited from Switcheroo / Hostile Takeover (both untested) — re-listed:
1. **`playableInclude.cards` with a computed list of hand card names** (Switcheroo item 1): if the filter is
   ignored every card lights up — Nopes, Locks and single toys would become playable and the state update would
   treat a lone toy as a pair (twin recall pulls nothing) and a Nope/Lock as a no-op card on the discard.
2. **`playerHand()` card objects exposing the deck's custom `kind`/`name` fields** to `getObjectFieldList`;
   `getCardField` on `lastActionResult.cards.0` (Hostile item 7).
3. **`recallCards` with `type: [kind]` + `qnt: 1`** pulling exactly one card of that kind from a hand (Hostile;
   Spy Noir does `type: ["action"]`), and with `cardNames` (the random steal).
4. **`getVotersByAnswer`** returning `[]` for an option nobody picked; `private: true` +
   `showResultInRealTime: false` on the reaction votes; `killPlayers` mid-loop and `makeAllPlayersAlive` in the
   loop for the rematch (Hostile items 7).
5. **Cached `duration` / `notification` / `label` / `qnt` / `images`** on `createNotification`, `playCards`,
   `moveCards`, `dealDeck` — the universal preset/cached/computed merge.
6. `checkWinCondition` on End game rather than on the vote group; `testData` on the staging setup (from the
   Switcheroo copy) left untouched.

New in this build:
7. **Which end of a deck is "next"**: Peek reads `getDeckCards(stock)` indices 0–2 and the Lock re-insertion puts
   the Spring at index 0 with `reverseOrder: true` (documented: "cards are added to the beginning of the deck"),
   assuming `dealDeck` deals from index 0 too (Switcheroo item 7, Expired's bury pattern). **First thing to
   check in the play-test**: Peek, then draw — the drawn card must be the first one Peek showed. If the engine
   deals from the other end, Peek shows the bottom 3 and "Top" means bottom: flip the two `reverseOrder` flags
   in `gen_jack_in_the_box.py` (`lock_the_box`) and read the last 3 for Peek.
8. **`moveCards qnt: k` takes the first k cards** and **a batch moved with `reverseOrder: true` keeps its internal
   order** — only "2nd from top" / "3rd from top" depend on this (Top / Middle / Bottom are right either way).
9. **`playOneCardByName` postHandler with a preset name** on a timed `playCards` (Grunt / Fugitive, prod) plays
   the DRAW card on timeout; `minCards` default 1 with `oneClick`.
10. **`createCardVote` with `postHandler: randomSelectForOneAnswerTargetVote`** — result read as
    `lastActionResult` (the list) per the validator's rule; `oneClick` / `allowSkipping:false` accepted fields.
11. **`moveCards cardType: "spring"`** (documented filter) for the rematch sort; **`dealDeck cardNames`** is not
    used (the DRAW card is dealt from a one-card bin instead).
12. **`listByDictionary`** mapping kinds → display names for the Peek text; `images` as a cached list of aliases
    on a private notification (the trivia setups use `images` lists; cardback padding for a short box).
13. **`integerDivide` / `minValue` on a deck length** for the Middle position; `equals` on the vote label vs the
    `positionTargets.N` strings-list refs.
14. **A `repeat` group inside the `[]` step loop** (Who holds a Nope) — prod games do this (Emeralds, Roundabout);
    it runs every step, cost is one emptyAction per player.
15. **`killPlayers` may mute the dead player's mic** (the dead-player module toggles MUTED_BY_GAME) — in the
    original, eliminated players keep chatting. If that happens, it is engine behaviour; `makeAllPlayersAlive`
    restores audio at the rematch.
16. Widget `[1,2]` at 40 % VERTICAL with a hand of up to ~15 cards below — untested layout; the box counter and
    the Spring label are the only board information.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners), game banner (6 s), one 2–5 s card per
  resolved action (attack / skip / favour / steal / shuffle / nope / yup / spring / lock / out), Peek private
  (8 s), winner. Plain draws are sound + count only.
- feedback_animatebox_empty_list → ✓ `animateBox` on `alive`, which is exactly one player when the loop exits.
- feedback_showscore_usage → ✓ once (+ secondScore) in beforeLoop; re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ `playableInclude.cards` = action cards ∪ paired toys ∪ DRAW, computed
  before every `playCards`; the Favour hand-over is "any card" by design (`playable: availableCards`).
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors / feedback_game_naming → N-A single team / ✓ own name, copy, palette, art, card
  names (Spring / Lock / Peek / Favour / toys — no kittens, no publisher text).
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ `startClip` per game, `endClip` in End game.
- feedback_card_game_required_setup → ✓ table decks `public`, `changeLayout HIGHLIGHT/VERTICAL 40`,
  `setImagesRow` transparent 230 + `increaseHandHeight`, `showAllPlayersHands` after the deal, every
  `playCards` has a `notification`.
- feedback_card_widget_defaults → ✓ wood texture on widget and hand.
- feedback_create_deck_and_roles → ✓ four `createDeck name: jack_in_the_box_cards` with `customName`s
  (`main_pool`, `spring_pool`, `lock_pool`, `pass_pool`); every invented deck is a `createCustomDeck`; roles
  list with the default player role.
- feedback_card_sets_format / feedback_card_json_required_fields → ✓ `sets.<name> = {card: 1}`; name/label/image
  on every card; validator 0/0.
- feedback_getcardfield_vs_getobjectfield → ✓ `getCardField` only in the `playCards` svc; `getObjectFieldList`
  on `playerHand` / `getDeckCards` objects elsewhere.
- feedback_posthandlers_and_duration → ✓ `playOneCardByName` / `playOneRandomCard` /
  `randomSelectForOneAnswerTargetVote` only on timed actions; every single-actor timer is the `allConnectedUsers`
  ifElse; the two reaction votes are fixed 6 s; the host vote is Emeralds verbatim (120 s).
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only, after each game.
- feedback_spectator_to_player_checklist → ✓ score (min), role, lists, layout; no one-off cards (hands are per
  game); leaver's cards recalled to the box and re-sorted by the rematch reset.
- feedback_no_parallel_for_action_loops → ✓ bare `[]` step loop with `isActionLoop` set in Step end.
- feedback_parallel_block_patterns → N-A no parallel blocks (the Nope window is a sequential vote, not a race).
- feedback_voteresult_shape → ✓ every single-choice read is `selectElement(append(list, fallback), 0)`.
- feedback_widget_hide_around_votes → ✓ every `createVote` (Nope, Yup, position, play-again) is wrapped in
  `removeWidget` / `restoreWidget`; the player-target pick is a `createCardVote` (widget stays).
- feedback_cards_vs_votes → ✓ 2- and 5-option decisions are votes; cards only where cards are physically
  chosen (play, hand over).
- feedback_select_central_widget_deck_result → N-A not used.
- describe: five keys, "Jack in the Box Overview", `2-5` both fields, `15 mins` = `time: 15`, fixed section
  names, `icon.png`, no `<b>`, square banner without text, tags from the live prod set → ✓.

## How to play-test it (Ankit)

1. ptr → New call → "Jack in the Box" → 3+ players → Start. Expect the cream welcome with the jack banner, the
   host's tutorial mixVote, then "Game 1 - Bob goes first / There are 2 Springs in the toy box" and a hand of
   7 + a Lock (Lock leftmost after DRAW). The widget shows the face-down box (counter, label "Toy box - 2
   Spring(s) inside") and an empty discard. Cameras show `0` and `8 cards`; Bob also holds a DRAW card at the
   far left of his hand. **Only** action cards, DRAW and toys held as a pair should light up (item 1).
2. Bob plays **Peek** (nobody else holds a Nope → no window): he alone gets "Peek: the top of the toy box" with
   three card images and names for 8 s. He then clicks **DRAW**: the drawn card must be the first one Peek
   showed (item 7). His count drops/rises correctly and the highlight moves to the next player.
3. Give someone a Nope: when the next player plays **Attack**, the Nope holder(s) get the 6-s "NOPE?" vote
   (widget hidden meanwhile). Click NOPE: "Alice nopes Bob's Attack", her Nope lands on the discard and Bob's
   turn simply continues (he still has to DRAW). Try it again with two Nope holders and have the second one
   click YUP in the follow-up window: "…cancels the Nope - the Attack goes ahead", and the victim's prompt reads
   "you owe 2 turns". Have that victim play Attack on their first owed turn: the next player owes 4.
4. **Favour**: the actor clicks a camera (createCardVote, widget still visible), arrows appear, the target gets
   "click the card you hand over" (their hand only), the card arrives in the actor's hand and both counts
   update. Play **two Teddies** by clicking one: the twin must go to the discard by itself, then the target pick
   and "steals a random card". **Skip** ends the turn with no draw; **Shuffle** shuffles the box.
5. Draw until a **Spring** comes up while holding a Lock: "SPRING! X opened the box! …but X has a Lock!", the
   Lock goes to the discard, the private Top / 2nd / 3rd / Middle / Bottom vote appears (widget hidden), then
   "X locks the box… 2 Spring(s) inside" and the box counter is unchanged. Pick **Top** and let the next player
   draw without a Lock: "SPRING! … no Lock. X is out!", their hand goes to the discard, they are killed, the box
   label drops to 1 Spring, the turn moves on. (If Top did *not* hit the next player, see item 7.)
6. Play to the last player standing: winner animation, "X wins game 1!", `1` on their camera, then the Reset /
   Keep / I'M SO DONE vote; choose Keep and check the rematch revives the eliminated players, empties the
   discard, deals 7 + Lock again with the right Spring count, and rotates the starting player. Between games
   have a spectator join: they arrive on the lowest score and are dealt in. DONE must end with the "wins" /
   "share the win" card.

## Pace rework (2026-10-05, Ankit's play-test; on staging, awaiting his test)

Supersedes the per-player piles, the Nope/Yup votes and the per-card notifications above.

- Table = [1,3]: toy box, ONE play pile (every card, Nope, Lock, eliminated hands), NOPE deck (placeholder card nope_btn, set button).
- No notification per card: each played card = its sound + animation over the player's camera (alias = card kind; toys per kind). Nope / Yup / Lock / Out are effects too. Remaining notifications: welcome, tutorial, game banner, Peek (private), game over.
- Nope window = selectCentralWidgetDeck on nope_deck, neededVotes 1, 7 s, pulse; actors = other living HUMAN Nope holders (bots excluded: they would click at once); skipped when nobody holds one. Clicker read via indexOf(values, nope_deck), so no defaultSelect. Yup = the same click for the other holders.
- Elimination: no killPlayers. alive/outPlayers kept in cache; out players get a blue highlightPlayers border, re-applied after every removeAllHighlights. Fixed: the out player's DRAW card now goes back to pass_bin (it used to go to the discard, leaving the next player with no DRAW).
- secondScore format ($1)🃏. Cards: Fluent Emoji 3D art (MIT) on the old colour frames, enlargeOnHover on every card. Media: gen_jack_in_the_box_media.py (14 LottieFiles animations, 16 CC0 Freesound sounds).
- Unverified: neededVotes-1 SCWD timeout result shape (handled either way); highlightPlayers red + blue at once.

- Fix (2026-10-05, Ankit's toast 'getObjectKeys argument is not valid'): a NOPE window that times out leaves lastActionResult = the previous action's result (the target vote's player id after a Favour / pair). The read is now guarded (a stale player-id result reads as an empty object), clicker = intersect(getObjectKeys, actors) like bs.json; actors = holders intersect allHumanPlayers(); reminder on playList.0 = actors.

## 2026-10-05 (round 3, Ankit play-test) — on staging, read-back match
- Steal/Favour arrow 3 s -> 1 s. Drawing a Spring = the one notification ("<name> drew a Spring!", Spring image, boing).
  Lock: lock effect held 2 s longer. No Lock: explosion sound (Freesound 182429, CC0) + Noto "exploding head"
  Lottie (CC BY 4.0) over the camera, 3 s, before the cards go to the pile. Clown "out" animation dropped.
- "Game N" -> "Round N" everywhere (headers, winner, clip, tutorial, rulebook).

## 2026-10-05 — new banner (same URL, hash-verified): navy polka dots, title, the Fluent clown jack on a coil out of
  a red box, Fluent toys around it, and a fan of five real card faces (Nope/Attack/Spring/Lock/Favor).

## 2026-10-05 — ON PRODUCTION (Ankit's call): `164a2177-8ddf-4c51-a382-9d82222044a4`
- Deck promoted first (same id), then the setup via the admin prod button; tagged "new"; raw + describe read back
  identical. Future edits: PATCH the prod id (deck + setup), never the prod button again.
