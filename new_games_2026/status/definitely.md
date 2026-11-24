# Definitely — build status (2026-09-19)

Retheme of Balderdash. 3–12 players, 4 mins/round, tags `word game, creativity, filler`.
Each round the Dasher secretly sees a prompt (obscure word / forgotten person / initials / obscure
film / real odd law) and its real answer; everyone else types a convincing fake; the truth and the
bluffs go on the board shuffled; everyone but the Dasher votes for the one they think is real.
Built from the wave-1 `who_said_that` generator structure (runtime `createCard` text cards in
pre-created slot decks, standard kit from `templates/enigma.json` + `templates/emeralds.json`).

## Where it is

| | |
|---|---|
| Staging setup | `9a5a4347-4beb-47cc-9afb-c60cb818c77f` on https://ptr.ludio.gg — name now **Definitely** (was "Definitely (WIP)", a Who Said That copy) |
| Deck | **none** — answers are runtime `createCard` text cards, so there is no `definitely_cards.json` and nothing under `/api/deck` |
| Game JSON | `game_jsons/definitely.json` — **0 errors / 0 warnings** (template `who_said_that.json` baseline: 0 / 0) |
| Describe JSON | `game_jsons/definitely_describe.json` — 0 / 0; url `dist_cards` |
| Generators | `scripts/definitely/gen_definitely_assets.py` (Pillow art + Cloudinary, `/usr/bin/python3`), `gen_definitely.py` (bank + kit → game JSON), `push_staging.py` (snapshot → PATCH raw → PATCH describe → re-GET → diff; `--verify` for diff only, `--dry` for snapshot only; snapshots in `scripts/definitely/staging_snapshots/`) |
| Content bank | `new_games_2026/content/definitely.json` — the real bank landed mid-build (v1, currently 200 entries: 60 Words / 40 People / 30 Initials / 40 Movies / 30 Laws); loaded into `strings.Default.definitelyBank` as `{category, prompt, answer}` (answers `.strip().rstrip(".")` at build time). My starter bank was overwritten by it — nothing of mine remains in the file. Re-run `gen_definitely.py` + `push_staging.py` if the bank changes again. |
| Push | PATCH raw 200, PATCH describe 200, re-GET: raw byte-equal to local, all six describe fields equal |

Assets (Cloudinary `images/zee_games/definitely/`, Pillow, flat colour, no third-party art; every URL
version-less and sha1-verified against both the versioned and version-less URL):
- banner 1080×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/definitely/banner.png
- wallpaper 1920×1080 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/definitely/wallpaper.jpg
- board (central-widget background) 1600×900 — https://res.cloudinary.com/liars-club/image/upload/images/zee_games/definitely/board.jpg

Play: `https://ptr.ludio.gg/?setup=9a5a4347-4beb-47cc-9afb-c60cb818c77f` (not opened by me — no live test, per brief).

## What a round does

1. **Round setup** — Dasher = `players[gameLoopIndex % numPlayers]` (rotates); `bluffers = players − Dasher`;
   the working `entries` list is refilled from `definitelyBank` when empty, shuffled, head popped by index
   (`sublist(1, n)`); `category / prompt / answer` read off the entry, `answerLower = toLowerCase(answer)`,
   `categoryQuestion = categoryQuestions[category]` (strings dict: Words "What does this word mean?", People
   "Who was this person?", Initials "What do these initials stand for?", Movies "What is this film about?",
   Laws "What does this real law forbid?"). Per-round state reset. `startClip`; Dasher highlighted coral; 7-s
   card to everyone "Round N: X is the Dasher / Category / prompt / question"; then a 10-s **private** card to
   the Dasher with the real answer ("keep it to yourself").
2. **Write bluffs** — `createInput` (text, private, 60 s, `get_all_values`, `maxCount 90`, `defaultValue ""`,
   actors = bluffers, reminder + one music track) → `answers` dict.
3. **Scan bluffs** (repeat numPlayers) — per bluffer: `toLowerCase(bluff) == answerLower` → `accidentals`;
   empty → `blanks`.
4. **Board setup** — `answers[Dasher] = answer` (the Dasher's slot IS the truth — one uniform author list);
   `slotAuthors = shuffleList(players − accidentals − blanks)`, `slotCount`, `slotDecks = first slotCount of
   the 12 pre-created slot_N decks`, `deckToAuthor = createDict(slotDecks, slotAuthors)`, `truthSlot`,
   `voters = bluffers − accidentals`, `noVoters`. Accidentals get **+2** and a 6-s "Too good!" card
   (skipped when none). `changeLayout` HIGHLIGHT/VERTICAL 50, `createGenericCardWidget` dims =
   `widgetDims[slotCount]` (1×1 … 3×4) on the teal board, slots labelled "1".."N".
5. **Populate board** (repeat slotCount) — one cream `createCard` per slot (font 8 %, ratio 1.6), "place"
   sound, 1-s beat.
6. **Dasher reads aloud** — 5-s private reminder "the real answer is card k", then a `selectCentralWidgetDeck`
   gate for the Dasher ("read every answer aloud in your best neutral voice… click any card to open the
   vote", 120 s / 1 s if disconnected, default slot 1).
7. **Vote** (skipped if `noVoters`) — ONE multi-actor `selectCentralWidgetDeck`: actors = voters, decks = all
   slots (self-vote allowed, scores nothing), `terminationCondition get_needed_votes`, `neededVotes =
   numVoters`, 45 s, `privatePrompt` (Dasher sees "waiting"), `pulse`. Result `{voterId: deckId}` → `votes`.
   No `defaultSelect`, so a timed-out voter simply has no entry (= no pick, no points).
8. **Tally votes** (repeat numPlayers, skipped if `noVoters`) — per voter: `pick = votes[p]` (default
   "none"), `author = deckToAuthor[pick]` (default "none"); `votedTruth = author == Dasher`; `fooled =
   author ∉ {none, Dasher, self}`. Skip-gated actions: append to `truthFinders` (names) / `truthFinderIds`;
   `fooledLists[author] += name` (`setCachedObjectFieldValue`, gated by `fooled` so eager evaluation cannot
   write a self-vote); **+2** to the voter; **+1** to the author.
9. **Dasher bonus** — `dasherFooledAll = !noVoters && truthFinders empty` → **+3** to the Dasher.
10. **Build reveal** (repeat slotCount) — one line per slot: truth → `k. "text" - THE TRUTH. Found by: A and B`;
    bluff → `k. "text" - X's bluff. Fooled: nobody / A, B and C`; accumulated into `revealText` with
    `<br/>`; `revealLabels` = author name or "THE TRUTH".
11. **Reveal** — `setDeckLabels` (author names, truth slot "THE TRUTH"), truth deck highlighted gold, truth
    finders highlighted + `animateBox success` (skipped when none), Dasher `animateBox winner` when nobody
    found it; one notification "The truth about <prompt>" with all lines + "Nobody found the truth - +3 for
    X, the Dasher!" / "A and B found the truth (+2 each)." (duration 6 + 2×slotCount s, clap or success
    sound); then a 40-s review gate for the Dasher ("click any card when everyone is ready") so the labelled
    board stays up; highlights cleared.
12. **Cleanup** (all slots → discard, `removeWidget`, `currentMinScore`) → **End game?** (Emeralds host vote,
    `checkWinCondition`) → **Reset scores** (`skip: !reset`) → **End clip** → **Change players** (both
    spectator flags, empty).

Scoring: +2 truth pick, +1 per player fooled by your bluff, Dasher +3 if nobody finds the truth, +2 for a
bluffer who types the real answer (their card is dropped, they sit out the vote). Most points wins; ties share.

## The "how do they vote" decision — one multi-actor selectCentralWidgetDeck (please read)

The brief offered "`selectCentralWidgetDeck` per player in a smart-parallel block, or a
`createCardVote`/target_poll over the cards — pick the cleaner one and say why". I used **neither
literally**: a single `selectCentralWidgetDeck` with `actors = voters` and `terminationCondition:
get_needed_votes, neededVotes: numVoters`.
- `selectCentralWidgetDeck` is natively multi-actor (docs: `actors: string OR Array`, result `{userId:
  deckId, …}`), so no parallel block is needed — **Sound Act Draw (prod)** does exactly this (actors =
  everyone but the current player, saves `votes = lastActionResult`, tallies in a `repeat numPlayers` group
  with `getCachedObjectValue(votes, players[repeatIndex], default)`). Fewer moving parts than N parallel
  branches writing to shared cache.
- `createCardVote` votes AT players' cameras, not at cards — wrong widget for "pick an answer".
- A `createVote target_poll` over the answer texts would need `removeWidget`/`restoreWidget` (board hidden
  while voting) and up to 12 ninety-character options as vote buttons.
- `neededVotes = numVoters` makes the action end the moment everyone has clicked; the 45-s `duration` covers
  AFK voters (no `defaultSelect`, so nobody is given a pick).
- **Unverified**: whether one voter's click is visible to the others in real time (the board game's votes
  are public and sequential, so either way is acceptable); and whether `neededVotes` accepts a cached
  value (Enigma/Buffalo/BS pass a preset 1). If it does not, drop the two fields — the action then runs to
  `duration` or (probably) until all actors have clicked.

## Deviations from the brief / spec, and things I could not verify without a call

1. **The Dasher's slot holds the truth** — instead of a sentinel "truth" author, `answers[Dasher] = answer`
   and `slotAuthors` is a shuffle of the real player list. Every lookup (author → name, fooled lists,
   labels) is uniform and there is no player-name call on a fake id.
2. **Accidental truth = +2 (brief) not +3 (Balderdash)**, detected by an exact case-insensitive match
   (`toLowerCase` both sides; the bank's answers have no trailing full stop, bluffs are not stripped). A bluff
   with a trailing period or an extra article will NOT match — the engine has no trim/replace selector. The
   near-miss ("essentially the true answer") judgement of the board game is not implemented; Ankit may want a
   host `createConfirmation` later.
3. **Blank bluffs are dropped from the board** (the player still votes). The brief did not say; a "(left it
   blank)" card would be an obvious non-truth and only shrink the pool of believable fakes.
4. **Self-vote allowed** (as in Balderdash: a decoy that scores nothing). `selectCentralWidgetDeck` takes one
   `decks` list for all actors, so per-voter exclusion is impossible anyway; the tally ignores author == self.
5. **Reading gate**: the Dasher reads the cards aloud and clicks to open the vote (Balderdash's central bit;
   the brief did not mention it). 120-s cap, 1 s if disconnected. A 5-s private reminder tells the Dasher
   which card number is the truth so they can read it in the same voice.
6. **No voters** (3 players, both bluffers typed the truth; or all bluffers accidental): the vote and tally
   are skipped, a 5-s card explains, the Dasher gets no bonus, the reveal still runs.
7. **Reveal card lists who wrote what and who fell for it** exactly as the brief asks — as one notification
   (6 + 2×slots seconds) PLUS relabelled slots and a gold truth deck, then a 40-s Dasher-clicked review gate
   so the board is readable after the notification closes.
8. **Play-again vote fires after every round** (Emeralds cadence); the Dasher advances by `gameLoopIndex`, so
   "Reset scores" keeps the rotation.
9. Engine points not proven by a shipped game (all pattern-backed, none flagged by the validator) — the
   wave-1 Who Said That assumptions still apply and are unverified too:
   - `neededVotes` fed from `cached` (see the decision section above).
   - `setCachedObjectFieldValue` used inside a `repeat` to grow a per-author list (Stitch Up uses it inside
     smart-parallel branches, Ballpark in a plain group). Gated by a skipCondition, so the eager-evaluation
     side effect cannot write on the wrong branch.
   - `createDict(keys: cached slotDecks, values: cached slotAuthors)` — An Apple a Day passes a cached list
     as `keys`.
   - `createInput.defaultValue: ""` for non-submitters and `maxCount: 90` (documented fields; Ballpark used a
     numeric default). Blank detection is `stringLength(toLowerCase(text)) == 0`, so an absent key (default
     "") and a submitted "" both count as blank.
   - `getObjectField(widgetDims, field: cached slotCount)` — a NUMBER field into a dict with string keys
     (Who Said That does the same with `numPlayers`).
   - `listToString(list, readable: true)` for "A, B and C" — documented, not seen in shipped JSON.
   - `ifElse` choosing between two LISTS for `sounds.list` on the reveal card (Things to remember recommends
     ifElse on `sounds.list`).
   - A `createNotification` `duration` computed at runtime (`add(6, multiply(slotCount, 2))`).
   - The 12 slot decks are created in `beforeLoopActions` and the widget lists the first `slotCount` each
     round; `slotCount` varies per round (dropped blanks/accidentals), so the widget is recreated each round
     with fresh dims (it is removed in Cleanup).
10. The pre-created staging copy carried Who Said That's name "(WIP)", banner, description, rules and tags;
    the describe PATCH replaced name/banner/description/rules/tags/url. `testData` (7 test players, Avalon
    role settings inherited from the original template chain) was left as is.
11. No memory note written (the brief's deliverables are the files above); the parent can fold this in.

## Standard kit / hoisting

- Tutorial: Enigma mixVote with `title` / `poll.targets` / `pollVoteTargetsOptions` / question format hoisted
  (`tutorialModeTitle`, `everybodyNobodyTargets/Options`, `fmtWhoNeedsTutorial`), colours dropped; 5 learner
  cards + `tutorial:false`. Welcome notification uses the host `formatString` (`fmtTeachMoment`), duration 8.
- Play-again: Emeralds vote with `playAgainTitle` / `playAgainQuestion` / `resetScoresKeepScoresTargets` /
  `keepScoresResetScoresOptions`; the `playAgain`/`reset` saveValueInCache left literal (validator parity).
- PostGame: Emeralds winner notification with `fmtWinnerLine` + `winsWord`/`shareWinWord` hoisted; `endClip`.
- `winnersInfo.userIds = getPlayersWithMaxScore`, `showScore` in `beforeLoopActions`.
- Every player-facing string is in `strings.Default` (54 keys incl. `bannerImg`/`wallpaperImg`, both vote
  target lists + options, `categoryQuestions` dict, `slotLabels`, `truthLabel`, `nobodyWord`,
  `definitelyBank`). `visualSettings` = teal `#1E3A34` / white / gold `#E0B341`; zero per-action colours. No
  strings key is ever written (`entries` is the working copy of the bank).
- Roster open: `turnSpectatorToPlayerActions` (newPlayer ← `waitingSpectator`, players/numPlayers via
  `allPlayers`, `setRole player`, score ← `currentMinScore` cached at Cleanup, `showScore`, `changeLayout`);
  `turnPlayerToSpectatorActions` (players/numPlayers, `changeLayout`); flags on the trailing empty "Change
  players" group. All per-round lists are rebuilt at Round setup; all 12 slot decks exist from the start.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ welcome, tutorial (learners only), one 7-s round card, one 10-s private
  truth card + 5-s reminder (Dasher only), the reveal (the payoff), winner. Accidental/no-voter cards only fire
  on those edge cases. Scores are on cameras.
- feedback_animatebox_empty_list → ✓ `truthFinderIds` animateBox/highlight skipped when empty; `dasherList` is
  always one player.
- feedback_showscore_usage → ✓ once in beforeLoop, re-sent only in the spectator transition.
- feedback_playable_card_enforcement → N-A no playCards / hands.
- feedback_adapted_game_win_condition → ✓ `playAgain` gate + `getPlayersWithMaxScore`.
- feedback_default_team_colors → N-A single "All" team.
- feedback_game_naming → ✓ rethemed to Definitely; own prompts (the bank), own copy, own art; no Mattel text.
- feedback_host_display_pattern → ✓ `getPlayerNamesByIds(host)` → `listToString` in the welcome;
  `getPlayerNameById(host.0)` in the mixVote.
- feedback_startclip_is_for_recording → ✓ `startClip` per round, `endClip` in "End clip" and postGame.
- feedback_card_game_required_setup → ✓ every widget deck `public:true`, `changeLayout HIGHLIGHT/VERTICAL`,
  standard avatar; no hands so no image row / showAllPlayersHands.
- feedback_card_widget_defaults → deliberate — own teal board instead of wood so the cream cards pop.
- feedback_getcardfield_vs_getobjectfield → ✓ neither used (answers are read from the `answers` dict).
- feedback_cards_vs_votes → ✓ up to 12 answers → cards; the vote IS a card click (multi-actor SCWD).
- feedback_widget_hide_around_votes → ✓ the only `createVote` (play-again) runs after `removeWidget`; the
  `createInput` runs before the widget exists each round.
- feedback_select_central_widget_deck_result → ✓ `getCachedObjectValue(votes, player, default "none")`, never
  `.deck`/`.player`.
- feedback_voteresult_shape → N-A no createVote/createCardVote result is read.
- feedback_no_parallel_for_action_loops → N-A no loops; `repeat` groups only.
- feedback_posthandlers_and_duration → ✓ no postHandlers; every timed single-actor action uses the
  `allConnectedUsers` ifElse duration; the multi-actor vote/input use plain durations.
- feedback_end_of_round_three_option_vote → ✓ Emeralds labels/icons, host-only.
- feedback_spectator_to_player_checklist → ✓ score (`currentMinScore` cached at Cleanup), role, lists, layout;
  no cards/one-off deals.
- feedback_parallel_block_patterns → N-A no parallel blocks (see the vote decision).
- feedback_ludio_string_linebreaks / no HTML in vote questions → ✓ `<b>`/`<br/>` only in notification text;
  the SCWD/input questions are plain.
- isAnnounceOnly → ✓ not used anywhere.
- describe: five keys, "Definitely Overview", `3-12` both fields, `4 mins/round` = `timePerRound`, fixed
  section names, `icon.png`, no `<b>`, tags from the live set → ✓.
- staging upload → ✓ open API PATCH, round-trip verified byte-for-byte; never touched try.ludio.gg.

## How to play-test it (Ankit)

1. ptr → New call → "Definitely" → 3+ players (bots fine) → Start. Expect the teal/gold welcome with the
   dictionary-card banner, then the host's Everybody!/Nobody! tutorial mixVote; accept it once and check the
   5 cards read well and do not replay in round 2.
2. Round 1: the 7-s card names the Dasher (highlighted coral) with the category, prompt and question; ONLY the
   Dasher then gets the 10-s "For your eyes only" card with the real answer; everyone else gets a private 60-s
   text box. Have one bluffer type the real answer exactly and one leave it blank: expect "Too good!" (+2 on
   the accidental's camera) and a board with two fewer cards than players.
3. After the input: the board appears (1×3 for 3 cards, 2×3 for 6…) with slots "1".."N", cream cards dropping
   in one per second in an order that is NOT the player order; the Dasher gets the 5-s "the real answer is
   card k" reminder (nobody else should see it), then the "read aloud, click any card" prompt; clicking any
   card must open the vote.
4. Vote: everyone but the Dasher (and the accidental) sees "Click the answer you think is the real one" with
   pulsing cards; the Dasher sees "Waiting for other players". The action must end as soon as the last voter
   clicks (not wait out 45 s). Let one voter time out to confirm it still ends and that player scores nothing.
5. Reveal: slot labels become author names with "THE TRUTH" on the gold-highlighted truth card; truth-finders
   get the success animation and +2; each bluff's author gets +1 per fooled voter; if nobody found it the
   Dasher gets +3 and the winner animation. The summary card lists every card with "Found by" / "Fooled:"
   names and the Dasher line. The Dasher's "click any card when ready" gate keeps the labelled board up.
6. Then the host sees Reset / Keep / I'M SO DONE. "Keep scores" → round 2 must rotate the Dasher and show a
   different category/prompt; "I'M SO DONE" ends with the winner / share-the-win banner. Between rounds, have
   a spectator join and confirm they arrive on the lowest score and bluff in the next round, and that a
   player leaving shrinks the board.

## No Dasher (2026-09-27, Ankit) — on staging, read-back MATCH
- The Dasher is gone. Everyone bluffs; the game adds the real answer as author `__truth__` (never name-looked-up;
  `rNameId` swaps in a real id). Scoring is +2 for the truth, +1 per player fooled, +2 for an accidental truth
  (sits out). The host clicks the truth to move on. Play-again every 3 rounds (`roundsSinceVote`).
  maxPlayers 12 → 13 slot decks.
- Smart bots only on the bluff createInput; the vote is back to random (Ankit's call).
- Deck-level `enlargeOnHover` on the slot decks too (card-level alone did not enlarge Ballpark's cards).
