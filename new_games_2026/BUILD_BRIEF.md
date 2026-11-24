# 2026 batch — build brief (wave 1: 10 games)

You are building ONE new Ludio game from this brief. Read, in this order, before writing any JSON:

1. `documentation/Things to remember.md` — the canonical engine rules. Everything in it applies.
2. The memory notes (plain markdown, read them with cat/Read) in
   `/Users/ankitbuddhiraju/.claude/projects/-Users-ankitbuddhiraju-Documents-claude-Code/memory/`:
   `feedback-new-game-standard-kit.md`, `feedback-no-live-playtesting.md`, `ludio-describe-json.md`,
   `ludio-game-json-workflow.md`, `ludio-variant-refactor-recipe.md`, `ludio-engine-strings-variants.md`,
   `ludio-engine-visualsettings-colors.md`, `ludio-tutorial-redo-recipe.md`, `feedback_spectator_to_player_checklist.md`,
   `feedback_spectator_flag_placement.md`, `feedback_pre_done_memory_audit.md`, `ludio-cloudinary-assets.md`,
   `feedback-sandbox-bash-guardrails.md`, `ludio-decks-and-colours.md`, `feedback_card_sets_format.md`,
   `feedback_create_deck_and_roles.md`, `feedback_parallel_block_patterns.md`, `feedback_voteresult_shape.md`.
   Also skim the rest of that directory's index (`MEMORY.md`) for anything relevant to your mechanic (trick-taking, drawing, votes…).
3. Your game's research file (`new_games_2026/research/<group>/<slug>.md` + the saved rules next to it).
4. Your template game JSON in `new_games_2026/templates/<template>.json` (+ `<template>_describe.json`) — a fresh copy from production. Copy its skeleton; do not "improve" its tutorial/play-again/postGame blocks, which the validator checks verbatim.

## Hard rules (Ankit, 2026-09-19)

- **Never touch production.** All writes go to `https://ptr.ludio.gg` (staging). Your setup id is pre-created — see the table below. `PATCH /api/setup/{id}` with `{"raw": <game def>}` needs no auth. Decks: `GET /api/deck` (match on `script.name`), `POST /api/deck {"script": …}` to create, `PATCH /api/deck/{id}` to update — never POST a second deck with an existing `script.name`.
- **No live play-testing.** Do not open a Ludio call, add bots, or click through a game. Validate, push, report. Ankit tests.
- **Standard kit, no exceptions:** tutorial (learners mixVote copied verbatim from `templates/enigma.json`, welcome notification with the host `formatString`, tutorial group ending in `tutorial:false`), end-of-round play-again host vote copied verbatim from `templates/emeralds.json`, `postGameActions` winner notification verbatim from Emeralds, `winnersInfo`, `showScore` in `beforeLoopActions`.
- **Strings hoisted from day one:** every player-facing string lives in `gameInitOptions.strings.Default` (copy, vote targets + `pollVoteTargetsOptions`, post-game copy, banner/wallpaper image aliases as `bannerImg`/`wallpaperImg` vars, the content bank as `<name>Bank`). Vote-result comparison literals reference the cached string, except inside the tutorial and play-again votes (validator parity — leave those literal).
- **Colours in `visualSettings`** (`backgroundColor`, `textColor`, `borderColor`); no per-action colour overrides unless a specific modal must differ — and then override the complete set.
- **Spectator ↔ player transitions** where the brief says "roster: open": `turnSpectatorToPlayerActions` + `turnPlayerToSpectatorActions` (recompute `players`/`numPlayers` via `allPlayers`, grant `currentMinScore` cached at round end, rebuild per-player decks/labels, end with `changeLayout`) and a final empty gameLoop group `{"name":"Change players","turnPlayersToSpectators":true,"turnSpectatorsToPlayers":true,"actions":[]}`. Where it says "roster: fixed": neither section, no flags.
- **Describe JSON** at `game_jsons/<slug>_describe.json`: five description keys, rules sections only from `Basic Rules / Advanced Rules / Win Conditions / Mechanics / Day Voting`, `icon: "icon.png"`, no `<b>`, **2–4 tags ONLY from**: card game, strategic, played in teams, social deduction, word game, filler, icebreaker, creativity, collaborative, push your luck, player elimination, trivia, drawing game, set collection, two player, card shedding, puzzle, role play, memory (+ `licensed` only for licensed titles). `url` = `../setups/ludio-v1-engine-setup/dist_cards/app.output.js` if the game uses createCard/createCustomDeck/createGenericCardWidget/dealDeck, else `…/dist/app.output.js` (Jackpot Genius alone uses `dist_waw`, Pitfall `dist_grids` — don't use those unless you inherit them). Push it with `PATCH /api/setup/{id}` body `{name, banner, description, rules, tags, url}`.
- **Validate** with `python3 documentation/validate_game_json.py game_jsons/<slug>.json` (game AND describe). Compare against the template's own validator output as the baseline — same or fewer errors/warnings. Never `tail` validator output.
- **Assets:** banner + wallpaper (and any card art) on Cloudinary under `images/zee_games/<slug>/` using the signed-upload snippet in `ludio-cloudinary-assets.md` (`invalidate=true`). Generate art programmatically (Pillow) — clean, legible, flat colour; no third-party IP, no copied artwork. Card games: one cards JSON at `game_jsons/<slug>_cards.json` whose `script.name` = `<slug>_cards`; sets are `{setName: {cardName: count}}`.
- **Retheme, don't copy.** Use the retheme name and theme below; write our own prompts/words; never reproduce the original publisher's text, card names or art.
- **Sandbox:** no heredocs, no `{`/`}` adjacent to quotes on the command line, no `cd X && …`. Put scripts in files and run them by path.

## Deliverables (all under the repo root `/Users/ankitbuddhiraju/Documents/claude/Code`)

- `game_jsons/<slug>.json` (validated), `game_jsons/<slug>_describe.json` (validated), `game_jsons/<slug>_cards.json` if a card game.
- Any generator script under `scripts/<slug>/` (card renderer, asset upload).
- Pushed to staging setup id (raw + describe fields) and deck (if any).
- `new_games_2026/status/<slug>.md`: what you built, staging id, deck id, asset URLs, every place you deviated from the rules or were unsure the engine supports something, and a 6-line "how to play-test it" checklist for Ankit.
- Final report back: the status file's contents.

## Wave-1 games

| slug | name (retheme of) | staging id | template | roster | bundle |
|---|---|---|---|---|---|
| expired | Expired (That's Not Lemonade) | c94d909c-29a8-443b-8fa9-14eed5900550 | shark | open | cards |
| ballpark | Ballpark (Bigger or Smaller) | 5ae556af-b6dc-4d9e-a484-13345bd8c262 | jackpot_genius | open | dist |
| who_said_that | Who Said That (The Game of Things) | a45c5541-0d27-4f15-9695-d74223690d5f | handshake | open | cards |
| triplets | Triplets (Trio) | efd92e17-4d40-411e-87f0-c670c8a5726f | piranha_puzzle | open | cards |
| one_word | One Word (Password) | ad094f49-31bb-44dd-b50f-491cecf8bff4 | enigma | open | cards |
| party_crasher | Party Crasher (Spyfall) | ca05b40d-7bb7-4a1b-992e-04eb12bd0eef | concealment | open | cards |
| hostile_takeover | Hostile Takeover (Coup) | db7970dc-dae1-4379-9164-da0f970960a1 | spy_noir | **fixed** | cards |
| hot_streak | Hot Streak (Card Sharks) | 27b25234-4101-4389-b0fc-df77532bf6ee | rainbow_blackjack | open | cards |
| my_favourite_things | My Favourite Things | b55c3161-bd83-4a91-9859-955a5bc9edb7 | braggart | open | cards |
| stitch_up | Stitch Up (Exquisite Corpse) | 6bf5e0fd-ef45-405a-998c-f89d6671d68d | sketchophone | open | cards |

Content banks live at `new_games_2026/content/<slug>.json`. If the file is present, load it into `strings.Default.<name>Bank`. If it is not there yet, write a starter bank of ≥ 40 good items yourself in that file (Ankit will review and replace) and build against it — the bank is data, the game must not depend on its size.

---

## Specs

### expired — Expired (That's Not Lemonade), 2–6 players, ~10 min, "filler, push your luck, card game"
Theme: a fridge full of milk cartons. 18 cards: 8 Fresh (+1 each), 2 Double (+2), 4 Ice (0, but cancels one Expired), 4 Expired. Round: shuffle, bury one card face-down. Players take turns: **Take** (draw the top card face-down into your pile — you may look, nobody else may) or **Pass** (you're out for the round; a passed player can't come back). Round ends when the deck is empty or everyone has passed. Reveal: 4 Expired (after Ice cancels) = you're spoiled, score 0; otherwise score Fresh + Double. Highest score wins the round; first to 3 round wins takes the game. Engine: `createCustomDeck` for draw pile + one face-down videobox deck per player (owner inspector only), `selectCentralWidgetDeck`/`createVote` Take-Pass per turn, `dealDeck`/`moveCards`, round-end reveal via `flipOverTopCard` on each pile, scores via `updateScore` (round wins as score, carton points as `secondScore`). Deck-size adjustment: 2–3 players remove 2 Fresh.

### ballpark — Ballpark (Bigger or Smaller), 2–40 players, 3 mins/round, "trivia, filler, icebreaker"
Two quantities of the same kind (counts, per-year rates, lengths, populations…). Left card shows its number; right card hides it. Everyone votes **Bigger** or **Smaller** (15 s, `createVote`, `oneClick`). Reveal with the actual number; correct = +1, and a streak bonus (+1 extra at 3 in a row, +2 at 5). 10 pairs per round; the right card becomes the next left card (chained). Optional **Fermi** finale: one item, everyone `createInput`s a number, closest wins +3 (Jackpot Genius pattern). Content: `ballparkBank` — list of `{label, value, unit, source}`; pair items only within the same `unit`. No cards needed; the two items can be shown in a notification pair or as two text cards in a 1×2 widget. Bundle: `dist` unless you use the widget (then `dist_cards`).

### who_said_that — Who Said That (The Game of Things), 4–13 players, 4 mins/round, "icebreaker, creativity, filler"
Prompt: "Things you shouldn't say at a funeral". Everyone writes one anonymous answer (`createInput`, private, 60 s). All answers appear as text cards (`createCard`) in a shuffled widget row, and are read out by the round's Reader. Starting left of the Reader: the active player picks an answer (`selectCentralWidgetDeck`) and picks who wrote it (`createVote`, targets = players still unmatched). Right: +1, that answer and that author are removed, the same player goes again; wrong: play passes left. When one answer is left, its author scores +2 and the round ends. Reader rotates. Answers are removed from the row on a match (move that card to a discard deck). Content: `promptBank` ≥ 150 prompts.

### triplets — Triplets (Trio), 3–6 players, 15 min, "card game, memory, filler"
36 cards: numbers 1–12 × 3, themed as triplets (three of the same baby animal). Deal per player count (3p: 9 each + 9 table; 4p: 7 + 8; 5p: 6 + 6; 6p: 5 + 6); table cards face-down in a widget grid. Hands are kept sorted (deal with `weight asc`). Active player reveals up to 3 cards one at a time: click **a face-down table card** (flips), or click an opponent's **Lo** or **Hi** deck (reveals that player's current lowest or highest card as an image in a notification to everyone, hand stays hidden), or their own Lo/Hi. If a revealed card doesn't match the first revealed card of the turn, the turn ends and table cards flip back (hand cards were never moved). Three matching = a Triplet: move those three cards (from hands via `recallCards`, from table via `moveCards`) to the active player's triplet pile (videobox deck). Win: 3 triplets, or the 7-triplet instantly. Lo/Hi decks: one 2-slot row per player in the widget with labels "<name> Lo" / "<name> Hi" (counter off), clickable only when it's not your own unless allowed. Rounds: play again vote after each game.

### one_word — One Word (Password), 4–12 players (two teams), 5 mins/round, "played in teams, word game, icebreaker"
Red vs Blue via the standard 2-team setup (host picks initial givers; givers rotate within team each word). A password (from `wordBank`, graded easy/medium/hard) is shown privately to both teams' current givers. Active team: giver types **one word** (`createInput`, 30 s; the engine rejects multi-word/hyphenated/containing-the-password via a selector check — an illegal clue forfeits the word), guesser (the rest of that team, `createInput` single answer, 20 s, or a target vote if you prefer one guesser) makes one guess. Miss → the same password passes to the other team with value −1 (10 → 1) and the clue history visible as text cards in the widget. Hit → that team scores the current value. First to 25 wins; then a 60-second **Lightning Round** for the leading team (as many one-clue passwords as possible, +2 each). Fuzzy match on guesses: case-insensitive, trailing-s tolerant; otherwise a host `createConfirmation` "count it?" (Open Trivia pattern).

### party_crasher — Party Crasher (Spyfall), 3–10 players, 8 mins/round, "social deduction, icebreaker, filler"
Content: `partyBank` — ~30 parties, each `{name, roles:[7 guests]}` (e.g. "Kids' birthday": clown, exhausted parent…). Round: pick a party; one random player is the **Crasher**; everyone else gets the party + a guest role by private notification; the crasher only learns they're the crasher. The bank has ~68 items (`kind: location | event`, mixed together — do not split by kind). **Each round, draw a random subset of 30 that always includes the real one, and show those 30 names in the central widget as text cards for the whole round** (Concealment's word-grid pattern; e.g. a 5×6 grid) — they're the crasher's guessing menu and everyone's reference. Re-draw the subset every round. No turns: an 8-minute free-conversation timer (players ask each other questions on voice; `createConversationGroup` everyone). At the timer (or when the host ends the round early via a host-only `createConfirmation`), everyone votes for the crasher (`createVote`, target_point). If caught, the crasher gets one guess at the party (`selectCentralWidgetDeck` on the grid) — right = crasher +2 and guests 0; wrong = guests +1 each. If not caught, crasher +2. Also give the crasher a private "I know the party — guess now" `createVote` running in a **dependent parallel block** with the timer if you can do it cleanly; if not, note it in status and ship the simpler end-of-timer flow.

### hostile_takeover — Hostile Takeover (Coup), 3–6 players, 15 min, "social deduction, card game, player elimination"
Roster fixed. 15 exec cards (3 each): **CFO** (tax: +3), **Fixer** (assassinate: pay 3, target loses influence; blocks: Counsel), **Auditor** (steal 2 from a target; blocks steal), **Headhunter** (exchange: draw 2, return 2; blocks steal), **Counsel** (blocks assassination). Everyone: 2 face-down cards in a videobox deck (inspector = owner), 2 coins (`score`). Turn: choose action + target via `createVote` (Income +1 / Aid +2 / Takeover at 7 coins, mandatory at 10 / CFO / Fixer / Auditor / Headhunter). Then a **reaction window**: `createVote` to all other living players — Allow / Challenge / Block as <role> (only options legal for that action), 12 s, `oneClick`, `get_all`; pick one challenger at random if several. Challenge: reveal the claimed card from the actor's deck (`flipOverTopCard`); has it → challenger loses an influence (they pick which via `playCards` to their public "lost" deck) and the actor swaps the revealed card for a fresh one; doesn't → actor loses an influence. A block can itself be challenged (one more identical window). Two influence lost → `killPlayers`. Last player standing wins. Build the state machine as explicit gameLoop groups with `skipCondition`s; keep the reaction windows two levels deep at most.

### hot_streak — Hot Streak (Card Sharks), 2 players or 2 teams (up to 12), 15 min, "played in teams, trivia, push your luck"
Standard 52-card deck (`createDeck` from the staging `classic_cards` deck, or your own), ace high, suits ignored. Each side has a face-down row of 7 in the widget (two rows). **Control question**: a 0–100 numeric estimate from `questionBank` ("Out of 100 people, how many…"); side A `createInput`s a number, side B votes Higher/Lower; reveal; the correct side takes control. Control run: for each next card, `createVote` Higher / Lower / Freeze (Freeze allowed only after ≥1 correct call this turn). Correct → `flipOverTopCard` on the next slot; wrong → this turn's revealed cards flip back except the base (implement as re-dealing that segment face-down) and control passes; Freeze keeps progress and passes. Clearing the row wins the game; best of 3 with rows of 7/7/5; the 4th question of a game is sudden death (no freeze). Team mode: the team votes (majority) for Higher/Lower; the number answer is a team `createInput` (scope team). Skip Money Cards.

### my_favourite_things — My Favourite Things, 3–6 players, 6 mins/round, "card game, icebreaker, strategic"
Round: each player gets a category (from `categoryBank`, e.g. "pizza toppings") and types six things via `createInput`s: their top 5 in order (rank 1 = favourite) and one they hate (rank 0, "broken heart"). The engine creates six text cards per player (`createCard`: text = the thing, hidden field `rank`, hidden field `author`) into a custom deck, then **deals each player's six cards to the player on their left** (`dealDeck`). Trick-taking over 6 tricks: leader plays any card; others may play any card (no follow — you don't know the ranks); the **lowest rank wins the trick** (1 beats 5), except the broken heart (0) beats a 1 only; ties → first played wins. Ranks are revealed as labels when the trick resolves. Scoring: 1 point per trick won; a bonus +2 for winning with the rank-1 card; the owner of a hand gets +1 each time their broken heart wins a trick (they enjoy the schadenfreude). Play-again after each round with new categories. Template: Braggart's trick loop with ordinal roles; hand cards need `ratio` omitted, text legible.

### stitch_up — Stitch Up (Gartic Phone: Exquisite Corpse), 3–12 players, 8 mins/round, "drawing game, creativity, filler"
Round: N chains (one per player), each a creature to draw from `promptBank` ("a rockstar octopus"). Three segments — head, torso, legs — each drawn by a different player: segment k of chain i is drawn by player (i+k) mod N. Segment 1: `createDrawing` (smart parallel, capture on, 90 s) with the prompt and the instruction "draw the HEAD and end your lines at the bottom edge". Segments 2–3: the drawer sees **only a thin strip of the previous segment** — build it as a Cloudinary transform of the captured URL (`c_crop,h_40,g_south` on the fetched image, `l_fetch:` if the capture isn't on our Cloudinary) shown as the prompt image and, if `createDrawing` accepts a background/`image` field (check the template and docs; if not, say so in status), painted on the canvas. Composite per chain: one Cloudinary URL that stacks the three captures top-to-bottom (fetch overlays with `g_south`/`y_` offsets; overlap the 40-px strips). Reveal: one `createNotification` per chain with the composite (8 s each), then everyone votes for their favourite creature (`createVote`, can't vote for chains they drew on); each of the three drawers of the winning chain +2. `takeWidgetScreenshot` + `createMoment` for the winner if cheap. Template: Sketchophone's chain rotation.

---

## Lessons from the first two builds (Expired, Ballpark) — read before you start

Both shipped at **0 errors / 0 warnings**; target that, not "same as template".

**Environment**
- `python3` is Homebrew's and has **no Pillow**; render art with `/usr/bin/python3` (Pillow 11.3). Validator/generators/push run on either.
- The Bash pre-hook denies heredocs, `{`/`}` next to quotes (even inside `python3 -c`), `cd X && …`, `$(…)`. Write every script with the Write tool, run by absolute path. `echo =====` errors in zsh — use `echo "-----"`.
- Structure your work as generator scripts under `scripts/<slug>/`: `gen_<slug>_images.py` (art + Cloudinary upload), `gen_<slug>_cards.py`, `gen_<slug>.py` (game JSON from the bank + skeleton), `push_staging.py` (deck POST/PATCH → raw PATCH → describe PATCH → re-GET → diff). Ballpark and Expired's scripts are good models.

**Templates and the standard kit**
- The `templates/*.json` are for structure only; some (Jackpot Genius) have no kit at all. Take the tutorial mixVote from `templates/enigma.json`, the play-again vote + postGame winner from `templates/emeralds.json` (the hoisted form used by Willpower/Shark is validator-approved). Leave the `"Everybody!"`, `I'M SO DONE`, `Reset scores` literals inside those two votes' saveValueInCache (parity).
- Emeralds' postGame `winner` is an engine-provided cache var (from `playersWinCondition.winners`) — it is not saved in the JSON; don't add one.
- Validator baseline on `templates/*.json` skips the deck check (no sibling `_cards.json`) — so it under-reports; aim for 0/0 on your own file.

**Engine facts learned**
- No number formatter and no list-filter selector: pre-format display strings and pre-group content at build time; read with `getCachedObjectValue(..., defaultValue: <computed fallback>)`.
- Never write the `strings` bank object; keep consumption state in a separately created dict (`createDict([], [])`).
- `createInput type:number` defaults non-submitters to 0 — set a sentinel `defaultValue` (e.g. -1) and treat negatives as "no answer". Whether the value arrives as number or string is unverified.
- Per-player "streak == n" without a loop: exact-length player lists with an `intersect` cascade in one saveValueInCache, computed longest-first.
- `showScore` `format` passed as a cached strings key works in the payload merge (unproven in shipped games — fine, but note it).
- Private "only you may look" = an `isAnnounceOnly` private `createNotification` with the card image (Not My Problem pattern); videobox-deck `inspectors` are not proven. Spectators see every notification.
- A card taken face-down to a videobox deck: `moveCards` with `facedown` + `cardNames` (give every card a unique name so `cardNames` is unambiguous).
- `equals(clickedDeck, "fridge")` string compare on a `selectCentralWidgetDeck` result works (Shark does it).

**Validator nits that cost a rerun**
- `selectElement(list, preset N)` → use `cached "list.N"`.
- Action key order is `key, skipCondition, payload, …` (build actions with `skipCondition` first).
- One `updateScore` must not list a player twice — split bonus awards into separate, usually-skipped actions.
- Transparent `setImagesRow` in a game with no `dealDeck` warns — omit it in no-hand games.
- `saveValueInCache` value params wrapped in `getCachedValue` warn — use `type: cached`.
- Widget decks referenced through a cached deck list can't be traced — set `public: true` on every widget deck.

**Staging push**
- The pre-created setup is a copy of the template, so pushing `raw` alone leaves the template's storefront copy in place: always also PATCH `{name, banner, description, rules, tags, url}`. Two partial PATCHes both 200; re-GET matches.
- Set the setup `name` to the final game name (drop " (WIP)") once the push is verified.
- Decks: `GET /api/deck`, match `script.name`; none → `POST` (201, note the id in status); exists → `PATCH /api/deck/{id}`. Never POST twice.
- Cloudinary: strip `/v\d+/` from the returned URL; brand-new public_ids serve immediately; re-uploads need `invalidate=true` (+ byte-perturb) per `ludio-cloudinary-assets.md`. Verify by hashing bytes, not by HTTP 200.
- Prefer showing a pair/prompt inside the vote or a notification over a widget when no cards are needed — a widget squishes votes and needs remove/restore around each one.
- **`isAnnounceOnly: true` = history-panel only, NO pop-up** (Actions doc; prod uses it for 1-s log lines). Never put it on a notification the player must actually see. Expired and Hostile Takeover shipped with it on key cards and were fixed.
