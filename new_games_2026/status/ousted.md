# Ousted (ex-Hostile Takeover)

**ON PRODUCTION 2026-10-10 (Ankit's call), tagged new:** setup `c176fe4c-1f05-4e61-b8b8-6b50af8462ab` (try.ludio.gg),
deck hostile_takeover_cards `c2b6a512` promoted first (same id on prod). Both verified byte-identical to local.
Future edits: PATCH the PROD setup id too (never click its prod button again). Staging stays db7970dc.
Last pre-launch change: bluff buzzer re-encoded quieter (-25 LUFS, lowpass 2.5 kHz).

**2026-10-10 - renamed Ousted and rebuilt as a board game (Ankit's play-test).** Same staging setup db7970dc and deck
c2b6a512 (deck script name kept as hostile_takeover_cards). Files: scripts/ousted/, game_jsons/ousted*.json.
The widget stays up all game, 2x7: the seven moves on top (illegal ones not clickable), Allow / Challenge / four
Block decks / the Ousted pile below. Moves and reactions are first-click selectCentralWidgetDeck (reaction window
repeats while people click Allow; humans only), targets via createCardVote, lost execs onto one face-up inspectable
Ousted pile, a proved claim is shown face-up on the Challenge deck. Most notifications are isAnnounceOnly. New art:
Fluent 3D emoji cards + a CC0 boardroom photo (Cloudinary images/zee_games/ousted/). Treasury is now the vault.
**2026-10-10, round 2:** turn 45 s, every reaction window 15 s; only reaction decks pulse; no Allow deck (doing
nothing lets it happen; a click that doesn't count drops that player and the window is re-made with the time left;
defaultSelect = the Boardroom so a timeout never registers as a click); the Boardroom pile now sits on the board.
Each move / challenge / block / proved / busted / lost / ousted has its own NEW sound (Freesound CC0,
audio/ousted/) and Noto animated-emoji Lottie (animations/ousted/) on the actor's camera, via
scripts/ousted/gen_ousted_media.py. Bot model switched to mimo-v2.6-flash (reshuffle pick timed out on DeepSeek).
**2026-10-10, round 3:** reaction row removed; board is 2x4 (7 moves + Ousted). Every player holds one copy of
each response card (set `responses`, r_allow / r_challenge / r_block_<role>, field `response`). Each window is a
smart-parallel playCards into the responder's own videobox (15 s, timeout = Allow, aiBotContext for bots); legal
cards per player via playableInclude (target-only blocks enforced; blocks still bluffable). Results are read from the
videoboxes in play order (`responseOrder`), first challenger / blocker counts; cards go back to hands before the next
window and at turn end. A proved exec is shown in its owner's videobox.
**2026-10-10, round 4:** no killPlayers; `alive` kept by hand. Status badge per camera via showFakeTeam
(Stoneball pattern): fake teams twoExecs (green) / oneExec (orange) / outExecs "Ousted" (grey), set to twoExecs at
each round start and updated on every lost exec.
**2026-10-10, round 5 (bug):** on staging bots played EXEC cards into their videoboxes in a response window and
the read crashed ("equals arguments are not same types ... undefined vs challenge"). Fixes, cause unconfirmed:
per-responder values now in index-keyed dicts (suspect: append() flattened the list-of-lists, leaving
playableInclude a bare string); a static preset playableExclude.cards = the 15 exec names on every response
playCards; the read compares the card `type` made text (intersected with responseTypes), never undefined.
Cards redrawn: role cards carry a gold ROLE tab, the six response cards (art r_*) share one slate background with a
RESPONSE tab.
**2026-10-10, round 6:** bots STILL played execs with the static playableExclude, so bots no longer go through
playCards at all: responses (block only with a real exec; challenge with 2 copies of the claimed exec or 1 in 10;
else Allow), lost execs (random exec) and reshuffle returns (2 random execs) are recallCards by type. Card returns
use dealDeck cardNames=response names. The mover's move card is moved from a hidden move_pool (set move_pool) into
their videobox after the click and back at turn end.
**2026-10-10, round 7 (crash):** FATAL "Cannot read properties of undefined (reading 'name')" on the first
challengeable move. Suspect: round 6's returns used dealDeck cardNames = all 6 response names on boxes holding 1 of
them. Back to dealDeck by count; mid-turn returns skip the mover (and the blocker in the block challenge); at turn
end the move card goes back to move_pool first. Unconfirmed until re-tested.
**2026-10-10, round 8:** status is now fake ROLES (status_two / status_one / status_out, names "2 execs" / "1 exec
left" / "Ousted", each on its own coloured team) via hideRole + showFakeRole - showFakeTeam only coloured the name.
Ousted players get a blue camera border (outPlayers, re-applied after every removeAllHighlights). Bots' response
cards held 2 s in view (they answer instantly). New sounds: lost = big explosion (derplayer 587194), ousted =
punchy explosion (misosound 251759) + evil "Game Over" voice (Rocotilos 178876), both CC0, 3 s animation hold.
**2026-10-10, round 9 (root cause):** dealDeck cardNames + targets=players dealt each response card to the host
only - the second human and every bot had no response cards. Now one pile per response card (sets pool_r_*, 6 copies)
and dealDeck qnt 1 to all players, no cardNames. This likely also explains "bots played execs": they had nothing else.
**2026-10-10, round 10 (cleanup):** bots never ignored playable filters - they only held execs (the deal bug).
Removed the workarounds: static playableExclude on responses and reshuffle, the rule-based bot paths (responses,
lost execs, reshuffle) and the 2 s bots-shown pause. Everyone, bots included, plays through playCards; bots use
aiBotContext on the response card and the reshuffle. Notes for rounds 5-6 above describe that wrong theory.
The notes below describe the ORIGINAL 2026-09-19 vote-based build.

## Original build status (2026-09-19)

Retheme of Coup. 3–6 players, fixed roster, ~15 min. Two secret exec cards and two coins each; claim exec powers you may not hold, challenge and block, last exec standing takes over the company.

## Where it is

| thing | value |
|---|---|
| staging setup | `db7970dc-dae1-4379-9164-da0f970960a1` on `https://ptr.ludio.gg` (name **Hostile Takeover**, type FULL) — raw + describe pushed, re-GET matches local byte-for-byte |
| deck | `c2b6a512-4a0c-4019-86dd-c21c6bc4e2d5`, `script.name` = `hostile_takeover_cards` (POSTed once, 201; no prior row existed — future updates must PATCH this id) |
| game JSON | `game_jsons/hostile_takeover.json` — **0 errors / 0 warnings** (template baseline spy_noir.json: 0 / 16) |
| describe | `game_jsons/hostile_takeover_describe.json` — 0 errors; tags `social deduction`, `card game`, `player elimination`; url `dist_cards` |
| cards | `game_jsons/hostile_takeover_cards.json` — 15 cards, 0 errors |
| generators | `scripts/hostile_takeover/gen_hostile_takeover_images.py` (Pillow art + Cloudinary upload + sha1 read-back), `gen_hostile_takeover_cards.py`, `gen_hostile_takeover.py` (game JSON), `push_staging.py` (deck POST/PATCH → raw PATCH → describe PATCH → re-GET diff; `--verify` for diff only) |
| assets | Cloudinary `images/zee_games/hostile_takeover/` — `banner.png` (1080², skyline + briefcase, no text), `wallpaper.png` (1600×900), `cardback.png`, `cheatsheet.png` (1400×1000 action table, wired to `gameInitOptions.cheatsheet`), and the five faces `cfo.png`, `fixer.png`, `auditor.png`, `headhunter.png`, `counsel.png` (600×840). All version-less URLs, bytes verified by sha1 against the live URL. Map in `scripts/hostile_takeover/hostile_takeover_images.json`. |

Play: `https://ptr.ludio.gg/?setup=db7970dc-dae1-4379-9164-da0f970960a1` (not opened by me — no live test, per brief).

## What was built

**Deck** (`hostile_takeover_cards`, one set `all`): `cfo_1..3`, `fixer_1..3`, `auditor_1..3`, `headhunter_1..3`, `counsel_1..3`. Unique names; fields `type` = `role` = role key (`type` lets `recallCards` pull one card of a role back to the Boardroom, `role` is what `getObjectFieldList`/`getCardField` read), `weight` 1–5 so hands sort by role.

**Table**: the two influence cards live in each player's **hand** (`dealDeck` 2 from `court`, hands private, `showAllPlayersHands` only opens the strip). Lost execs are played face-up into the player's **videobox deck** (`createVideoboxDecks`, face-up), so everyone sees who has lost what next to the camera. Coins = main score (`showScore`, big number); games won = `secondScore` ("N won"). The central widget is a 1×1 `court` pile ("Boardroom") that exists because `playCards` requires a widget; it is **hidden** (`removeWidget`) for the whole turn and only restored around the two `playCards` moments (lose an exec, Headhunter reshuffle), so none of the votes compete with it. `changeLayout HIGHLIGHT/VERTICAL 35%`, transparent `setImagesRow` 230 for the hand.

**Game structure**: one `gameLoop` iteration = one full game; a nested `[]` loop = one turn per iteration (the only nesting level). Groups, in order:

- *New game*: (rematch only) `makeAllPlayersAlive`, recall all hands + every videobox deck to `court`; then shuffle, deal 2 each, coins := 2, `alive := allLivePlayers`, starter rotates with `gameNum`, 6-s banner.
- *Turn setup*: `actor = players[turnIdx]`; a dead actor's turn is skipped end to end (`skipTurn`, and `actionAlive` starts as "actor is alive"); every per-turn var is reset; `actionTargets` = legal move list from coins (≥10 → Takeover only; ≥7 adds Takeover; ≥3 adds Fixer).
- *Choose action*: private `target_poll` vote to the actor (30 s / 1 s if disconnected, oneClick, icons per option). AFK → first legal option (Income, or the forced Takeover). Label → internal key via `actionKeyByLabel`; derives `claimRole`, `needsTarget`, `cost`.
- *Choose target* (Takeover / Fixer / Auditor): private `target_point` vote over `othersAlive` (20 s); AFK → random target; `drawArrows` actor → target.
- *Announce and pay*: cost deducted (7 / 3), announce toast (`isAnnounceOnly`) with the claimed exec's card image.
- *Reaction window* (skipped for Income and Takeover): one `target_poll` `createVote` to **all other living players**, 12 s, oneClick, `get_all_votes`, hidden live results, options restricted per the table below. Result parsing: `getVotersByAnswer` for each option; **one challenger at random** among challengers; blocker = random CFO-claimer for Aid, or the target if the target picked a block option (a non-target's block click on a hit/audit is ignored — the question says "Only X can block").
- *Challenge: resolve*: `claimProved = contains(roles in actor's hand, claimRole)`. Proved → challenger becomes `pendingLoser`, actor's shown card goes back to the Boardroom (`recallCards type=[role] qnt 1`), shuffle, fresh card dealt. Bluff → actor becomes `pendingLoser`, the move dies, the Fixer's 3 coins are refunded. One notification shows the claimed card and the outcome.
- *Lose an exec (A)*: `restoreWidget` → `playCards` (loser picks 1 card → their videobox, 20 s, `playOneRandomCard`) → `removeWidget` → "X loses the Y" → if hand empty: `killPlayers`, coins := 0, "X is out"; recompute `alive`, `targetDead`, `actionAlive` (actor dead ⇒ move dies).
- *Block declared* → *Block challenge window* (everyone except the blocker, [Allow, Challenge], 12 s) → *Block challenge: resolve* (same prove/bluff logic on the blocker; proved ⇒ block stands, move dies; bluff ⇒ blocker loses an exec, move goes ahead) → *Block stands* (unchallenged block ⇒ move dies) → *Lose an exec (B)*.
- *Resolve*: coins (+1/+2/+3), audit (`min(2, target's coins)` moved), hit/takeover (`pendingLoser := target`) → *Lose an exec (C)* → reshuffle (`restoreWidget`, deal 2, `playCards` 2 face-down back to `court` with `playMultipleCards`, shuffle, `removeWidget`).
- *Turn end*: `turnIdx++`, `alive := allLivePlayers`, `isActionLoop = |alive| > 1`.
- *Game over*: winner = `alive`, +1 win (secondScore), `animateBox` + clap, banner. Then the **Emeralds host vote** (Reset / Keep / I'M SO DONE) — this is the only play-again vote and it only appears once a game has ended, so a rematch keeps the same roster. Reset zeroes the wins tally (coins are reset by every new game anyway). `End game` group carries `checkWinCondition`.

**Action × legal reactions as implemented** (`reactByAction` in strings; "Block" clicks by anyone other than the named blocker are ignored):

| action | cost | reaction window actors | options offered | who may block | challengeable | block challengeable by |
|---|---|---|---|---|---|---|
| Income (+1) | – | none (no window) | – | nobody | no | – |
| Aid (+2) | – | all other living players | Allow, Block as CFO | anyone (random CFO-claimer if several) | no | everyone except the blocker |
| Takeover (pay 7; forced at 10+) | 7 | none (no window) | – | nobody | no | – |
| CFO: Tax (+3) | – | all other living players | Allow, Challenge! | nobody | yes (one random challenger) | – |
| Fixer: Hit (pay 3) | 3 (refunded only if the actor's claim is successfully challenged) | all other living players | Allow, Challenge!, Block as Counsel | target only | yes | everyone except the blocker |
| Auditor: Audit (steal 2) | – | all other living players | Allow, Challenge!, Block as Auditor, Block as Headhunter | target only | yes | everyone except the blocker |
| Headhunter: Reshuffle | – | all other living players | Allow, Challenge! | nobody | yes | – |

Order of resolution inside one window: challenge first (a failed challenge does not cancel a block the target also clicked), then block, then the block's own challenge window, then the effect.

**Standard kit**: welcome notification (host `formatString`, duration 8) → tutorial `createMixVote` (shark/enigma hoisted form, `"Everybody!"` literal kept) → 6-card "Tutorial" group ending in `tutorial:false`; Emeralds play-again vote + postGame winner notification (willpower's hoisted form, `I'M SO DONE` / `Reset scores` literals kept); `playersWinCondition.winners = getPlayerNamesByIds(alive)`, `winnersInfo.userIds = alive`; `showScore` ×2 in `beforeLoopActions`; `visualSettings` palette (`#101820` / `#f5f1e6` / `#c9a227`), zero per-action colours; all 86 strings in `strings.Default` (incl. `bannerImg`/`wallpaperImg`, every vote's targets + `pollVoteTargetsOptions`, the announce/react/challenge copy as dicts keyed by action). Roster fixed: no spectator sections, no flags, `allowSpectatorBecomePlayer/allowPlayerBecomeSpectator: false`.

## Deviations from the brief / spec, and things I could not verify

1. **Influence cards are a hand, not a face-down videobox deck.** The brief's "2 face-down cards in a videobox deck (inspector = owner)" relies on videobox inspectors, which no shipped game proves; a hand is always visible to its owner and gives the native pick UI for "choose which exec to lose" and the Headhunter exchange. Consequences: the challenge reveal is a **notification showing the claimed card** (proof is automatic — if the card is in hand it is shown; a player can never "decline to prove", which is never a better choice anyway) rather than `flipOverTopCard`; the *lost* card goes face-up to the videobox deck exactly as the spec asks.
2. **Non-target block clicks are ignored** on a hit/audit (the single combined window offers the same buttons to everyone; the question text says "Only X can block"). Splitting into per-voter option sets would need a parallel block of two votes, which the brief asked me to avoid.
3. **The court/Boardroom widget is hidden almost all game.** `playCards` needs a widget (validator errors otherwise), but a 1-card pile is not worth the vertical band, and hiding it keeps every `createVote` warning-free. I do not know how the engine renders the 35 % VERTICAL band while the widget is removed; if it looks empty, lower `LAYOUT_PERCENT` in `gen_hostile_takeover.py` or keep the widget visible and accept ~6 "vote while widget visible" validator warnings.
4. **Scores**: coins are the main score (what players watch every turn); games won are the secondScore. So the Emeralds "Reset scores / Keep scores" options reset/keep the **wins tally**; coins reset with every game regardless. `winners` = the last game's survivor (not most wins across rematches).
5. **AFK actor at 10+ coins** launches the forced Takeover on a random target (rule-faithful but chaotic). AFK elsewhere: Income / random target / no reaction / random card lost / random 2 cards returned. Disconnected actors resolve in 1 s.
6. **A player can lose two execs in one turn** (double danger) — implemented naturally by the three separate "Lose an exec" groups. A target that dies from a lost challenge before the hit lands is simply skipped (`targetDead`).
7. Engine assumptions not proven in a shipped game (pattern-backed, flagged for the play-test): `getVotersByAnswer` returns `[]` for an answer that was not among that vote's targets (I look up all four block labels every window); `playerHand()` card objects carry the custom `role` field (Expired reads custom fields off deck-card objects, NMP via `getCardField`); `recallCards` with `type: [<role>]` + `qnt: 1` pulls exactly one card of that role from a hand (Spy Noir does `type: ["action"]`); `killPlayers` mid-loop keeps the dead player's hand/videobox intact, and `makeAllPlayersAlive` mid-loop (only seen in `postGameActions`) revives them for the rematch; `oneClick` on a `target_point` vote; `private: true` + `showResultInRealTime: false` on the reaction windows means the turn's actor sees only the announce toast during those 12 s.
8. Validator: a sibling build fixed the `setImagesRow` false positive (transparent 230-px rows were not counted as "tall enough") in the shared `documentation/validate_game_json.py` while I was working; my 0/0 depends on that uncommitted fix.

## Procedural notes

- Same pipeline as Expired/Ballpark: `/usr/bin/python3` for Pillow, every script written to a file and run by path, validator never `tail`ed.
- The pre-created staging setup was a Spy Noir copy named "Hostile Takeover (WIP)" with Spy Noir's banner/description/rules; the describe PATCH replaced all of it and set the final name.
- The scratchpad directory is shared between sibling builds (a scratch script of mine was overwritten mid-session) — prefix scratch files with the game slug.

## Pre-"done" design audit

- feedback_notifications_sparingly → ✓ — welcome, tutorial, game banner, one announce toast per move, one card per challenge / block / loss / resolution (announce-only where nothing needs reading).
- feedback_animatebox_empty_list → ✓ — the only `animateBox` runs on `alive`, which is exactly one player when the loop exits.
- feedback_showscore_usage → ✓ — main + secondScore set once in beforeLoop; no spectator transitions to re-send them.
- feedback_playable_card_enforcement → ✓ — both `playCards` are "any card in hand" by design (you choose which exec to lose / which 2 to return); `playable: availableCards`.
- feedback_adapted_game_win_condition → ✓ — `winners = alive`, `gameOverCondition = NOT playAgain`, Emeralds host vote gates the end.
- feedback_default_team_colors / feedback_game_naming → N-A / ✓ (rethemed "Hostile Takeover", own exec names).
- feedback_host_display_pattern → ✓ — `getPlayerNamesByIds(host)` → `listToString` in the welcome text.
- feedback_startclip_is_for_recording → ✓ — startClip/endClip bookend the session.
- feedback_card_game_required_setup → ✓ — `court` public, VERTICAL layout, transparent 230 image row after the tutorial vote, `showAllPlayersHands` after the deal, card-player avatar, every `playCards` has a `notification`.
- feedback_card_widget_defaults → ✓ — wood texture for the hand and the widget.
- feedback_getcardfield_vs_getobjectfield → ✓ — `getCardField` only on `lastActionResult.cards.0` inside `playCards`; hands read with `playerHand` + `getObjectFieldList`.
- feedback_card_json_required_fields / card_sets_format → ✓ — validator-clean, `{name: 1}` set.
- feedback_end_of_round_three_option_vote → ✓ — Emeralds labels/icons, host-only, after each game.
- feedback_spectator_to_player_checklist → N-A — roster fixed.
- feedback_no_parallel_for_action_loops → ✓ — bare `[]` turn loop with `isActionLoop` set in "Turn end".
- feedback_posthandlers_and_duration → ✓ — `playOneRandomCard` / `playMultipleCards` only on timed `playCards`; votes read `lastActionResult.voteResult` (no vote postHandlers); every single-actor timer is the `allConnectedUsers` ifElse.
- feedback_voteresult_shape → ✓ — every single-choice read is `selectElement(append(voteResult, fallback), 0)`.
- feedback_widget_hide_around_votes → ✓ — widget hidden through every vote, restored only around `playCards`.
- feedback_parallel_block_patterns → N-A — no parallel blocks.
- feedback_cards_vs_votes → ✓ — 7 action options and ≤ 4 reaction options are votes; cards only where cards are physically chosen.
- describe: required fields, fixed section names, no `<b>`, `icon.png`, square banner without text → ✓.

## How to play-test it (6 lines)

1. Open the staging setup with 3+ players (bots work for AFK paths); take the tutorial once and check the 6 cards (the cheatsheet card is also under the in-game "Cheatsheet" button).
2. Turn 1: the highlighted player gets the private move vote (Income / Aid / CFO / Auditor / Headhunter only — Fixer needs 3 coins, Takeover 7); pick **CFO: Tax** and have the others click **Challenge!** — the reveal card must show whether the CFO was really in hand, the right person must get the "click the card you give up" prompt, and their lost card must appear face-up by their camera.
3. Pick **Aid** and have someone click **Block as CFO**; then have a third player challenge the block — check the block-stands / block-fails texts and that the +2 only lands when the block fails.
4. With 3 coins pick **Fixer: Hit** on a target: the target should see "Block as Counsel", others only Allow/Challenge; a non-target clicking Block must do nothing. Let the hit land and confirm the 3 coins were spent; then challenge a bluffed Fixer and confirm the refund.
5. **Headhunter: Reshuffle**: the Boardroom pile should appear, 2 cards get dealt, the actor returns 2 face-down, the pile disappears. **Auditor** on a 1-coin player should steal exactly 1. Reach 7 coins → Takeover; reach 10 → the vote offers only Takeover.
6. Play to the last exec standing: winner banner + "1 won" on their camera, then the Reset / Keep / I'M SO DONE vote; choose Keep and check the rematch revives the eliminated players, clears the face-up execs, deals 2 fresh cards and 2 coins, and rotates the starting player; DONE must end with the winner card.
