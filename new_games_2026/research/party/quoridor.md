# Quoridor
- **Also known as:** Quoridor Classic, Quoridor Mini, Quoridor Kid (children's edition, 7×7 board, 4 fences); Gigamic "Modern Classics" line
- **Designer / Publisher / Year:** Mirko Marchesi / Gigamic / 1997
- **Players:** 2–4 (best at: 2; 4-player is a listed variant)
- **Playtime:** 10–20 min (BGG lists 15)
- **BGG weight:** 1.82 / 5 (BGG 624)
- **Rules source:** https://cdn.1j1ju.com/medias/fe/36/08-quoridor-rulebook.pdf — `OFFICIAL PDF` (Gigamic rule sheet, English, 2 pages; Gigamic's own host at en.gigamic.com/files/media/fichiers/regles_quoridor_2011-gb.pdf returned HTML on fetch)
- **Saved as:** research/party/quoridor.rules.pdf

## Core loop
A 9×9 board; each player's pawn starts in the centre of their base row and must reach any square of the opposite row. On your turn you either move your pawn one square orthogonally, or place one of your fences (10 each in 2-player, 5 each in 4-player). A fence is 2 squares long and sits in the groove between two pairs of squares, blocking movement across it; fences may never completely seal a player off from their goal row (every pawn must always have some path). When pawns are orthogonally adjacent with no fence between, the mover may jump over the opponent; if a fence is behind the opponent, the jumper may instead step diagonally to either side. Out of fences, you must move. First to reach the far row wins.

## Structure (one line each)
- **Turn structure:** sequential, alternating
- **Hidden information:** none (perfect information)
- **Components:** 9×9 board with grooves; 4 pawns; 20 fences (2-player: 10 each; 4-player: 5 each); no cards, dice or timer
- **Player interaction:** blocking / route denial (indirect), pawn jumping
- **Elimination:** no
- **Scoring / win:** no points; first pawn to reach the opposite edge row wins; 4-player: one winner, jumping more than one pawn forbidden
- **Teams / roles:** none
- **Content needs:** none

## Complexity
1 — move or place a wall; the only subtle rules are the jump-over cases and "never fully block a path", which the engine must validate by path-search.

## Unusual mechanics
- Wall pieces occupy edges/grooves between cells (2 cells long, orthogonal), not cells — needs an edge-graph board model, not a cell-only grid.
- Legality check requires a reachability search (BFS) after every fence placement to guarantee each player still has a path to their goal row.
- Jump-over and diagonal-jump rules when pawns are adjacent.
- Pure abstract, deterministic, no cards or randomness — a card-game engine would need a generic grid/board widget.
