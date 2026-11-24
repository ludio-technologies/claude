# Ludio capability rubric (for scoring "ease of implementation")

## Primitives that exist (proven in prod games)
- Card decks: `createDeck` (store) / `createCustomDeck`; hands via `dealDeck`; `playCards` from hand (playable filters); `moveCards`, `recallCards`, `shuffleDeck`, `sortDeck`, `flipOverTopCard`, `discard`.
- Central card widget: grid of decks, `dimensions [rows, cols]`; proven up to **10x15** (Dodgeball), **9x9** (Intransitive), 6x10 (Cops & Robbers). Players click a deck via `selectCentralWidgetDeck`. Deck labels, counters, highlights, inspectors (who can see what).
- Per-player videobox decks (`createVideoboxDecks`, face-up or face-down) — cards displayed on a player's camera tile; `createPlayersDecks`.
- Votes: `createVote` (target players / answers / target_point), `createMixVote`, `createCardVote`, `createConfirmation`.
- Text input: `createInput` (natively parallel, private), `createOneWordClue`, `createMessage`.
- Drawing: `createDrawing` whiteboard (per player / per team, capture URL).
- Word grid: `createCodenames`, `setMasterClue`, `teamTurn` (Codenames-family only).
- Roles / teams: `setRole`, `showRole`, `hideRole`, `showFakeRole`, `showTeam`/`showFakeTeam`, `getPlayersFromTeam`.
- Voice: `createConversationGroup`, `createTeamsConversationGroups`, `createIndividualConversationGroups`, `mutePlayers`.
- Elimination: `killPlayers` (dead-player actions exist).
- Scores: `showScore`/`updateScore` (+ secondScore), `orderByScore`.
- Flow: `repeat`, `parallel` (independent / dependent / smart), nested `[]` loops, `skipCondition`, timers (`duration`) with postHandlers for AFK.
- Visuals: notifications (with images), highlights, `animateBox`, `drawArrows`, `changeBackground`, `changeLayout`, sounds (soundboard), `startClip`, `takeWidgetScreenshot`, `createMoment`.
- Live-ish: smart-parallel `[]` loop gives real-time-ish simultaneous actions (Mafia Shootout).
- Spectator <-> player transitions mid-game.

## Things that DON'T exist / are painful
- **All cards are the same size** (blocks Peep Spotting as-designed).
- No dice — emulate with a shuffled deck or random selectors.
- No free-form board / hex grid / edge placement (Quoridor walls, Cryptid hexes).
- No drag-and-drop; every spatial action = "click a deck cell".
- No hidden movement on a map unless emulated with private decks.
- `createVote` while central widget shown squishes UI -> prefer `selectCentralWidgetDeck`.
- Content-heavy games need a bank (prompts/words/trivia) — extra prep, and licensed prompt decks can't be copied verbatim unless licensed.
- Physical dexterity / speed-slap / stacking: not possible.
- Images per card must be produced (Cloudinary) — art cost scales with unique cards.

## Ease score (1-5)
5 = near-reskin of an existing prod game or pure trick-taker/shedding game on the standard template
4 = standard primitives, new loop, <60 unique cards, no new UI tricks
3 = needs a clever emulation (grid as decks, dice as cards, hidden bid via videobox) but all within primitives
2 = needs a fragile emulation OR heavy content production OR 100+ unique card images
1 = needs a primitive that doesn't exist (mixed card sizes, hex map, free placement, dexterity)

## Fun-fit score (1-5)  (Ankit: simple games do better than complex ones)
5 = teachable in 30s, 15 min, 4-10 players, high interaction / laughs
4 = teachable in 2 min, 20 min, 3-8 players
3 = moderate rules (weight ~2), 30 min, or narrow player count (2p)
2 = weight 2.5+, 45 min+, or needs table-talk that video calls blunt
1 = heavy, long, or the fun is in the physical bits
