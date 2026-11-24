# Animal Chess (Jungle / Dou Shou Qi)
- **Also known as:** Jungle, The Jungle Game, Dou Shou Qi (斗兽棋, "fighting animal game"), Animal Chess, Children's Chess, Oriental Chess, Animal Kingdom, Jungle King (Waddingtons UK, 1960s). **Identification confirmed:** the 2-player Chinese board game on a 7×9 board with 8 ranked animals per side, rivers, traps and dens (BGG 4031 "Jungle"). Not to be confused with Dōbutsu Shōgi (Japanese "animal shogi", 3×4 board) or Chinese Checkers.
- **Designer / Publisher / Year:** traditional / public domain (many editions: ABRA, Yellow Mountain Imports, Waddingtons) / 20th-century Chinese, exact origin obscure
- **Players:** 2 (best at: 2)
- **Playtime:** 15–30 min
- **BGG weight:** 1.75 / 5 (BGG 4031)
- **Rules source:** https://en.wikipedia.org/wiki/Jungle_(board_game) — `PUBLIC SUMMARY` (no single official rulebook; there are known rule variants). Also: https://www.ymimports.com/pages/how-to-play-jungle ; BGG file "Dou Shou Qi (Chinese Animal Chess) Rules" (filepage 33966, login required)
- **Saved as:** research/party/animal-chess.rules.md

## Core loop
Two players (Blue moves first) each control 8 animals on a 7 columns × 9 rows board. Rank strongest→weakest: Elephant 8, Lion 7, Tiger 6, Leopard 5, Wolf 4, Dog 3, Cat 2, Rat 1. On your turn move one piece one square orthogonally. A piece captures by moving onto an enemy of equal or lower rank, with exceptions: the Rat may capture the Elephant (from land only); the Elephant cannot capture the Rat (common variant) — in the Wikipedia base rules the rat-in-water is simply immune to land pieces. Two 2×3 rivers sit mid-board: only the Rat may enter water (a Rat in water cannot be captured by land pieces and cannot capture onto land); Lion and Tiger may jump the river lengthwise (Lion also across), landing on the first land square beyond and capturing there, unless any Rat sits in the intervening water. Each player has a Den (centre of back row — you may never enter your own) flanked by three Traps: an enemy piece standing in your trap has rank 0 and can be captured by anything. Win by moving any piece into the enemy Den, or by capturing all enemy pieces.

## Structure (one line each)
- **Turn structure:** sequential, alternating
- **Hidden information:** none (perfect information; a Stratego-style hidden-piece variant exists but is non-standard)
- **Components:** 7×9 board (63 squares) with 2 dens, 6 traps, 2 rivers of 6 squares each; 16 pieces (8 per side, ranks 1–8); no cards, dice or timer
- **Player interaction:** direct capture, blocking (Rat blocking river jumps)
- **Elimination:** no (pieces are eliminated; players are not)
- **Scoring / win:** no points; win = enter the enemy den or capture all enemy pieces; a player with no legal move is usually counted as losing (varies)
- **Teams / roles:** none
- **Content needs:** none

## Complexity
2 — chess-lite; the rank-capture rule is instant, but river jumping, rat/elephant exceptions and trap demotion are a dozen special cases and several are disputed between editions (must pick one ruleset and state it).

## Unusual mechanics
- Fixed 7×9 board with terrain (water, traps, dens) that alters movement and capture; needs a board widget, not cards.
- Conditional jumping moves (Lion/Tiger over rivers, blocked by rats).
- Rank-based capture with exceptions (Rat vs Elephant; trap sets rank to 0; own den forbidden).
- Rule variants abound (tiger vs lion parity, elephant capturing rat, leopard jumping, universal traps) — the digital version must declare its variant.
