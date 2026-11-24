# Old Money — build status (2026-09-20)

Retheme of High Society (Knizia). 3–5 players, ~15 min per season. Open auctions for status cards with a fixed secret bankroll of 106; disgrace cards are reverse auctions; the 4th green card ends the season; the poorest player is cast out; highest status wins.

## Where it is

| thing | value |
|---|---|
| staging setup | `817a481d-9049-4142-a0c4-72122ad6f7e0` on `https://ptr.ludio.gg` (name **Old Money**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `51c688aa-d5da-477d-8a63-59eb20aec181`, `script.name` = `old_money_cards` (POSTed once — no prior row existed; future updates must PATCH this id) |
| game JSON | `game_jsons/old_money.json` — **0 errors / 0 warnings** (template baseline `game_jsons/markup.json`: 2 / 5) |
| describe | `game_jsons/old_money_describe.json` — 0 errors; tags `card game`, `strategic`, `push your luck`; url `dist_cards` |
| cards | `game_jsons/old_money_cards.json` — 28 cards, 2 sets (`wallet` 12, `status` 16), 0 errors |
| generators | `scripts/old_money/gen_old_money_images.py` (Pillow art + Cloudinary upload, contact sheet), `gen_old_money_cards.py`, `gen_old_money.py` (game JSON), `push_staging.py` (deck POST/PATCH → raw → describe → re-GET diff; `--verify` for diff only) |
| assets | Cloudinary `images/zee_games/old_money/` — `banner.png` (1080²), `wallpaper.png` (1600×900), `cardback.png`, `guide.png` (scoring reminder), `pass.png`, `money_1..25.png` (11), `lux_1..10.png`, `prestige.png`, `fauxpas.png`, `passe.png`, `scandale.png`. 30 files, all version-less URLs, bytes verified by sha1 against the live URL. Map in `scripts/old_money/old_money_images.json`. |

Play: `https://ptr.ludio.gg/?setup=817a481d-9049-4142-a0c4-72122ad6f7e0` (not opened by me — no live test, per brief).

## What was built

**Deck** (`old_money_cards`):
- set `wallet` (one player's hand): `pass` (type pass, rank 0, weight 0 so it sorts first) + `money_1, _2, _3, _4, _6, _8, _10, _12, _15, _20, _25` (type money, `rank` = value). The game does `createDeck set:wallet customName:wallet` + `dealDeck` **once per player per season** (prod Markup's "bids" pattern), so hands are identical and card names are unique within a hand.
- set `status`: `lux_1..lux_10` (type luxury, rank = value), `prestige_1..3` (type prestige, `green: 1`), `fauxpas`, `passe`, `scandale` (type disgrace; `scandale` has `green: 1`). Unique names so `moveCards.cardNames` is unambiguous.

**Board**: central widget `[2,5]`, ratio 0.71, wood background. Row 0: `status_deck` (face-down, counter, label "Status deck: N of 4 green cards seen"), `auction` (the flipped card), `spent` (face-down counter), `bin` (discarded status cards, inspectable), `guide` (empty deck whose `emptyImage` is the scoring cheat-sheet). Row 1: `bid_0..bid_4`, one per seat, inspectable (eye icon shows every laid card), labelled "Name: status S" between auctions, "Name: bid X" / "Name: passed" during one, "Open seat" for unused seats. Status cards a player has won go to their **videobox deck** (face-up, counter). Money remaining is the **secondScore** ("$106" → …); the main score counts seasons won.

**Season** (one gameLoop iteration):
1. *Round start*: hide hands (they were revealed at the previous season's end), reset every per-season dict, secondScore ← 106 for all, shuffle the status deck, relabel the deck; *Deal wallets* (repeat numPlayers: createDeck wallet + dealDeck all 12, sorted by weight); *Label seats* (repeat 5, clamped index); 6-s "Season N — X opens the bidding" card.
2. *Auction loop* (`[]` nested loop, ends when `gameOver`):
   - **Flip status card**: read the top card's fields, `moveCards` it face-down to `auction`, `flipOverTopCard`, bump `greenSeen`, `gameOver = greenSeen >= 4`; labels + a 6-s notification (luxury / prestige / disgrace blurb from a `blurbs` dict keyed by card type, "X bids first"; or "The 4th green card — the season is over").
   - **Init auction** (skipped when over): `bidders = players`, `currentPlayer = starter`, `highestBid = 0`, `bids = {}`.
   - **Bidding turn** (`repeat 60` — 5 players × 12 cards is the hard bound; every action skips once `auctionOver`): `auctionOver |= len(bidders) <= 1`; compute `canBeat = money[cur] > highestBid`; highlight; **`playCards`** (oneClick, 30 s / 1 s if disconnected, `playable: availableCards`, `playableInclude.cards` = pass + all money names if `canBeat`, else `["pass"]`; `postHandler playOneCardByName pass`) into a hidden `temp` deck. **Pass** → `dealDeck temp → hand` (the PASS card comes back), `dealDeck bid_i → hand` (laid money comes back), `bids[cur] = 0`, `passer = cur`, `auctionOver = isDisgrace`, label "passed", announce-only log line + sound. **Raise** → `moveCards temp → bid_i`, `bids[cur] += rank`, `raised = bids[cur] > highestBid`, update `highestBid`/`highestBidder`, label "bid X". **Advance** (only when the player passed or completed a raise): `nextBidder = nextPlayer(bidders, cur)` *before* removing a passer from `bidders`. A player whose laid total is still ≤ the high bid keeps the turn and plays another card (or passes).
   - **Resolve auction** (normal): winner = `bidders.0`, pays `bids[winner]` (bid pile → `spent`, `money[winner] -= paid`, secondScore updated), card → winner's videobox, `lux`/`luxRanks`/`prestige` dicts updated, 5-s "X wins <card> for N" (or "for free"). Starter ← winner. If the winner owed a Faux Pas discard, the luxury just won and the Faux Pas card go straight to `bin`.
   - **Resolve disgrace**: taker = first passer; card → taker's videobox; `passe`/`scandale` flags set; *Others lose their bids* (repeat numPlayers: everyone with `bids[p] > 0` has their pile moved to `spent`, money and secondScore reduced); Faux Pas → the taker's **lowest** luxury (`minValue(luxRanks)` → `lux_<n>` by name) and the Faux Pas card go to `bin`, or if they own none `fauxOwed[taker] = 1` with a notice. Starter ← taker.
   - **Refresh seat labels** (repeat numPlayers): status = `(lux − 5·passe) × pow2[prestige]`, halved if scandale (the rulebook's order: Passé before doubling, Scandale last).
3. *Season end*: **Final tally** (money, status, best luxury per player) → **Poorest** (`minValue(getObjectValues(finalMoney))`) → **Find cast out** → "everyone tied" guard → **Rank players** (`(status+100)·100000 + money·100 + bestLuxury`, cast-out players get −1) → **Best rank** → **Pick season winners** → **Season results**: `showAllPlayersHands` (hands revealed as in the rulebook), +1 season point to the winner(s), winner animation + clap, 15-s results card listing every player's status, money left and "CAST OUT".
4. *End game?* — Emeralds host vote (Reset / Keep / I'M SO DONE) after every season, widget hidden around it; Reset zeroes the season score.
5. *Recall status cards* (videoboxes → `status_deck`), `bin`/`auction` → `status_deck`, all hands → `trash`, `spent`/`temp` → `trash`; `currentMinScore`, round++, starter rotates; `checkWinCondition`; empty "Change players" group with both spectator flags.

**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (the validator-approved hoisted enigma copy used by Shark/Expired, `"Everybody!"` literal in svc) → 6-card "Tutorial" group ending in `tutorial:false`; play-again vote + postGame winner notification from Emeralds in Willpower's hoisted form (`I'M SO DONE` / `Reset scores` literals kept); `winnersInfo.userIds = getPlayersWithMaxScore`; `showScore` ×2 in `beforeLoopActions`; `visualSettings` palette (`#f7f0de` / `#124230` / `#c9a24a`, `increaseHandHeight`, wood `cardHandBackgroundImage`), zero per-action colours; every string in `strings.Default` (67 keys incl. `bannerImg`/`wallpaperImg`, vote targets + options, post-game copy, the `blurbs` dict); the only preset copy left outside `strings` is the two parity literals in the play-again svc.

**Spectators** (roster open): `turnSpectatorToPlayerActions` = newPlayer ← `waitingSpectator`, players/numPlayers via `allPlayers`, `setRole player`, score ← `currentMinScore`, both `showScore`s, `createVideoboxDecks` rebuilt, spectator `showHand`, `changeLayout`. `turnPlayerToSpectatorActions` = players/numPlayers, `createVideoboxDecks`, `changeLayout`. Transitions fire only at the end-of-loop group, after every card has been recalled, so the joiner simply gets a wallet and a seat label at the next season start (wallets are dealt to `players` every season; seat labels are recomputed for all 5 seats every season).

## Deviations from the brief / rulebook, and things I could not verify

1. **One card per play.** The rulebook lets you lay several money cards at once; here you lay them **one at a time** and keep the turn until your laid total beats the high bid (or you pass). Same outcome, no multi-select and no `preHandler` (unproven on either host). The prompt shows the high bid and your laid total each time.
2. **Money remaining is public** (secondScore "$N"). In the original, spent money is face-down and remembering it is part of the game; online, making the cast-out race visible seemed the better trade. One `showScore` line to remove if you want it hidden (the `money` dict and hand stay secret either way).
3. **Faux Pas discards the lowest luxury automatically** instead of letting the taker choose — nobody would ever choose otherwise. The deferred case ("discard the next luxury you win") is implemented (`fauxOwed`).
4. **Ties for the season**: rulebook order (most money left, then single most valuable luxury) is encoded in one rank number; if players are still tied all of them get a season point. If **everyone** has the same money left, nobody is cast out (otherwise no one could win). If no one qualifies, the card says "Nobody wins the season".
5. **Scoring model**: main score = seasons won (+1 per season, Expired's pattern), so "Keep scores" across seasons means something; status itself is shown on the seat labels and in the results card. Status can be a `.5` (Scandale halving an odd total) — it is shown as-is.
6. **Fixed 5-seat widget** (`[2,5]`) regardless of player count so a roster change never needs the widget rebuilt; with 3–4 players the spare seats read "Open seat". Row 0 always shows five decks (deck, auction, spent, discards, scoring guide).
7. **AFK = pass** (`playOneCardByName pass` on the 30-s timer; disconnected actors get 1 s). A player who can no longer beat the high bid gets only PASS as a playable card.
8. **Everyone passes without bidding** → the last player takes the card free (rulebook). First-to-pass on a disgrace card with nobody having bid → they take it and nobody loses money (rulebook).
9. Unverified-in-engine but pattern-backed: `createDeck` re-created per player per season under the same `customName` (prod Markup does this per auction); `dealDeck` with no `qnt` dealing a whole deck back to a hand (Markup's pass); `playableInclude.cards` passed as a **cached** list (Markup computes it inline — same payload merge); `getCardField(cached "lastActionResult.cards.0", …)` (Willpower, prod); `moveCards` face-down into `auction` then `flipOverTopCard` as the reveal (Expired's reveal); `emptyImage` on an empty custom deck given a URL (doc says URL; Expired passed an alias); `setDeckLabel` with a cached deck name and a computed label; `getCachedObjectValue` on the `pow2` dict with a numeric key against string keys (Pickle/MFT/Ballpark do the same, unverified); `minValue`/`maxValue` on number lists and `getObjectValues` on a dict; `repeat` + group-level `skipCondition` on the same group; `createVideoboxDecks` with `counter: true` and face-up cards holding several status cards; `hideAllPlayersHands` at season start after `showAllPlayersHands` at season end; a `[]` loop containing a `repeat 60` group whose actions all carry skip conditions once the auction is over (Markup does 21).
10. **`isAnnounceOnly: true` is used only on the "X passes" log line** — the seat label flips to "passed" and a sound plays, so no pop-up is needed. Every notification the player must see is a normal pop-up.
11. Not built: ordinal "1st/2nd/…" fake roles for bidding order (Markup has them) — the highlighted camera and the prompt name the current bidder instead.

## Procedural notes

- `python3` (Homebrew) has no Pillow; renderers run with `/usr/bin/python3`. Validator/generators/push on either.
- Bash hook denies heredocs and `{` next to quotes — every script was written with the Write tool and run by absolute path; edits to the generator via the Edit tool or a scratch patch script.
- `templates/markup.json` was not in `new_games_2026/templates/`; the prod copy at `game_jsons/markup.json` (+ `markup_cards.json`, `markup_describe.json`, untracked) was used. Its validator baseline is 2 errors / 5 warnings.
- The staging setup was a Markup copy named "Old Money (WIP)" with Markup's banner/tags; both partial PATCHes (raw, then `{name, banner, description, rules, tags, url}`) returned 200 and the re-GET matches local for every field. Name set to **Old Money**.
- Deck: `GET /api/deck` had no `old_money_cards` row; `POST` → 201 `51c688aa-…`. Never POST again — PATCH that id.
- Cloudinary: brand-new public_ids, served immediately; every live URL's sha1 matches the local render (30/30).

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ — welcome, tutorial, season start, one card per flip, one per auction result, Faux Pas notices only when they happen, one results card; passes are announce-only log lines.
- feedback_animatebox_empty_list → ✓ — winner animateBox skips when `seasonWinners` is empty.
- feedback_showscore_usage → ✓ — main + secondScore once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → ✓ — `playableInclude.cards` = pass + money, or pass only when the player cannot beat the high bid.
- feedback_adapted_game_win_condition → ✓ — `getPlayersWithMaxScore` + `playAgain` gate.
- feedback_default_team_colors / game_naming → N-A / ✓ (rethemed "Old Money").
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the game.
- feedback_card_game_required_setup → ✓ — widget decks public, `changeLayout VERTICAL`, transparent `setImagesRow` (230, hands hold 12 cards), card avatar; hands stay hidden (`showHand` to spectators only) — `showAllPlayersHands` only at the reveal.
- feedback_card_widget_defaults → ✓ — wood texture on the widget and the hand.
- feedback_getcardfield_vs_getobjectfield → ✓ — `getCardField` only on the played card id inside `playCards`; `getObjectField` on `getDeckCards` objects.
- feedback_card_json_required_fields / card_sets_format → ✓ — validator-clean, sets are `{name: count}`.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only, every season.
- feedback_spectator_to_player_checklist → ✓ — score, role, lists, videobox decks, spectator hand view, layout; wallets and seat labels are rebuilt for everyone each season.
- feedback_no_parallel_for_action_loops → ✓ — bare `[]` loop with `isActionLoop`, `repeat` for the bidding turns (Markup's shape).
- feedback_posthandlers_and_duration → ✓ — `playOneCardByName pass` only on the timed `playCards`; duration is the `allConnectedUsers` ifElse.
- feedback_deck_vs_hand_movement → ✓ — dealDeck deck→hand, recallCards hand→deck, moveCards deck→deck only.
- feedback_widget_hide_around_votes → ✓ — removeWidget / restoreWidget around the play-again vote.
- describe: required fields, fixed section names, no `<b>`, `icon.png`, square banner, tags from the live set → ✓.

## How to play-test it (6 lines)

1. Open the staging setup with 3–5 players (or bots); accept the tutorial once and check the 6 cards read well, then confirm it does not replay in season 2.
2. Season 1: every player should hold PASS + 11 money cards sorted 1…25, the "$106" second score, the 2×5 table (deck counter 16, five seat labels "Name: status 0" / "Open seat"), and the first status card flips face-up with its pop-up naming the opener.
3. Bidding: the highlighted player lays one card at a time — the seat label shows "bid X" and the turn moves on only once X beats the high bid; play PASS mid-raise and confirm the laid cards come back to your hand and the label says "passed"; let the timer expire and confirm it auto-passes.
4. Auction end: the last bidder's pile goes to Spent (counter up), their $ drops by the bid, the card appears next to their camera and the seat label shows the new status; an auction where everyone else passes immediately should be "for free".
5. Disgrace card: the first PASS ends it — the passer gets the card, everyone who had laid money loses it (Spent counter + $ scores), Faux Pas removes the lowest luxury to Discarded (or is deferred and later fires on the next luxury won).
6. Fourth green card: no auction, hands revealed, results card lists status/money with the poorest marked CAST OUT and the right winner getting +1; the Reset / Keep / I'M SO DONE vote appears; choose Keep and check season 2 re-deals fresh wallets, resets $ to 106 and rotates the opener; have a spectator join at that boundary and confirm they get a hand and a seat label.

## Revamp (2026-10-05, Ankit's play-test; on staging, awaiting his test)

Supersedes seasons, the play-again vote, the top row, videobox decks and the status labels above.

- ONE game: the 4th green card ends it; Game over sets playAgain False + checkWinCondition. winners / winnersInfo = seasonWinners (cast-out aware), not getPlayersWithMaxScore.
- Scores: main = live status (Update status group, every auction, shown to all). secondScore = money, private: showScore secondScore from [p] to [p] per player in Deal wallets (the trivia nights' per-team pattern); revealed to everyone in End board and again in postGame.
- Board: auction + bid_0..n-1, 2 rows (3p 2x2, 4-5p 2x3), labels = names only. status_deck / spent / bin off the board; green count in the flip pop-up.
- Hand: won status cards dealt to the winner's hand (dealDeck auction cardNames); one guide card per hand (deck set guide x5, weight 400); unplayable because playableInclude only ever lists PASS + money. Faux Pas discards via recallCards from the hand. showAllPlayersHands after the deal.
- End: Show the piles (recallCards type [luxury, prestige, disgrace] from each hand into their bid deck) -> End board (createGenericCardWidget again, seat decks, [1,n]; decks are inspectable) + money revealed -> results card + winner animation.
- Validator 0/0. Unverified: per-player showScore secondScore hiding others' money (pattern-backed, trivia); recreating the widget at the end; recallCards type list from a cached var.

## Third pass (2026-10-05; on staging)

- Board = status_deck (public, face down, counter) + auction (enlargeOnHover) + one bid pile per player; 2 rows, cols = (n+3)//2.
- Auction pop-up: header Auction N (auctionNum), image = the card's alias (lux_1..10 all registered), text = worth (worthLuxury / worthTexts).
- Pile labels: Name, or Name: total during the auction (reset on a pass and after every auction in Update status).
- Passers: passedList, blue highlightPlayers re-applied after each removeAllHighlights in the bidding turn; cleared at auction end.
- Deck: enlargeOnHover on every card. Money cards = Fluent money bag + value only; PASS = PASS + 'all the money you bid returns to your hand'.

## 2026-10-05 (round 3, Ankit play-test) — on staging, read-back match
- Won + disgrace notifications show the card image; disgrace text "($1)" bug fixed (tookText now formatted).
- Win: cha-ching (Freesound 209578) + Noto champagne Lottie over the winner, then a silent notification.
  Disgrace: crowd gasp (Freesound 324898) + Noto flushed face over the taker, then a silent notification.
  scripts/old_money/gen_old_money_media.py. Old "win" (success) sound removed.
- Auction label just "Up for auction" (disgrace keeps "DISGRACE - first to pass takes it"); draw pile label
  "N green cards left" (4 - greenSeen; "1 green card left").

## 2026-10-05 — ON PRODUCTION (Ankit's call): `d01fe5a7-b6de-473c-9fd4-c355c4e0db57`
- Deck old_money_cards promoted first via the admin prod button (same id `51c688aa` on prod, script matches).
- Setup via the admin prod button; tags + "new"; raw / rules / tags / description read back identical.
- Future edits: PATCH the prod id (never the prod button again).
