# Digging For Dinos
- **Also known as:** "Diggin For Dinos" (some retailer listings). Not the unrelated tile game "Draw 4: Dig for Dinos" (BGG thread 3147910) or "Dig 'Em Up Dinos".
- **Designer / Publisher / Year:** Andrew Stiles / 3WS Games (Th3rd World Studios) / 2025–26 (BGG lists 2026; on Board Game Arena)
- **Players:** 2–4 (best at: 2–3 per BGA; BGG poll too thin)
- **Playtime:** 15–30 min
- **BGG weight:** 1.33 / 5 (BGG 414633, 176 ratings, avg 6.66)
- **Rules source:** official rulebook PDF is on BGG ("Rule Book First Printing", https://boardgamegeek.com/filepage/317345, login-gated, not downloadable by curl); public rules text: https://en.doc.boardgamearena.com/Gamehelpdiggingfordinos — `PUBLIC SUMMARY`
- **Saved as:** research/party/digging-for-dinos.rules.md

## Core loop
A square grid of face-up fossil tiles (dig sites) with each player's two wooden paleontologist tokens standing on it. On your turn: move one of your paleontologists in a straight line in a direction shown on its current face — one face allows orthogonal moves, the other diagonal — jumping over any number of tokens to the next empty tile (never onto another token, never off the grid; if no legal move exists, relocate to any open tile); then flip that token to its other face (so it alternates orthogonal/diagonal); then pick up the fossil tile you *moved from* and refill that gap from the current era stack (Era 1 → 2 → 3). Each tile shows a dinosaur species, its skeleton position, and two values: left = points if the dinosaur stays incomplete, right = points for the whole completed set. Completing Velociraptor or Deinosuchus lets you immediately flip one of your tokens. The game ends when the last Era-3 tile is placed or someone completes their fourth dinosaur; finish the round, everyone collects the tiles under their tokens, then score: incomplete tiles at their left value, complete sets at their right value once. Most points wins; ties by largest completed dinosaur.

## Structure (one line each)
- **Turn structure:** sequential, clockwise
- **Hidden information:** none on the board; the era draw stacks are face-down (random refill)
- **Components:** wooden fossil tiles in 3 era stacks (exact count not in public text; BGG 2p/4p support suggests ~40–60 tiles for a 5×5–6×6 grid), 8 double-sided paleontologist tokens (2 per player, orthogonal/diagonal faces), dinosaur set reference; no cards, dice or timer
- **Player interaction:** spatial blocking (tokens block landing squares but can be jumped), racing for set pieces, denial
- **Elimination:** no
- **Scoring / win:** set collection — left value per incomplete tile, right value per completed dinosaur; end on Era-3 exhaustion or 4th completed dinosaur; highest score wins
- **Teams / roles:** none
- **Content needs:** none (fixed tile set)

## Complexity
1.5 — move-jump-flip-collect is one sentence; the two-face movement alternation and "collect the tile you left" are the only things to remember.

## Unusual mechanics
- Square-grid movement with **alternating movement mode per token** (orthogonal ↔ diagonal), leap-over-any-tokens sliding, and a "no legal move → teleport" fallback.
- You collect the tile you **depart from**, and the gap refills immediately from an era-ordered stack (grid never has holes).
- Tile-based set collection with dual scoring values per tile.
- Needs a grid/board widget with tokens rather than a hand of cards; otherwise fully deterministic apart from tile draws.
