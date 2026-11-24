# Minesweeper
- **Also known as:** Microsoft Minesweeper, Winmine, Mines (SunOS 1987), Mined-Out (1983 ancestor)
- **Designer / Publisher / Year:** Robert Donner & Curt Johnson / Microsoft (Windows Entertainment Pack) / 1990; genre concept public domain, countless clones
- **Players:** 1 (solitaire; competitive play is time-trial or shared-board race)
- **Playtime:** 1–10 min per board (Beginner < 1 min; Expert 2–10 min)
- **BGG weight:** n/a (video game)
- **Rules source:** https://en.wikipedia.org/wiki/Minesweeper_(video_game) — `PUBLIC SUMMARY` (no publisher rulebook; rules are folklore-standard)
- **Saved as:** research/party/minesweeper.rules.md

## Core loop
A rectangular grid of covered cells hides a fixed number of mines. The player clicks a cell to open it: a mine ends the game (loss); otherwise the cell shows a digit 0–8 = number of mines in its 8 neighbours, and a 0 auto-opens all its neighbours recursively (flood fill). The player may right-click to flag a suspected mine (flags are bookkeeping only; the mine counter = total mines − flags). "Chording" (click a satisfied number) opens all its unflagged neighbours. The game is won when every non-mine cell is open; the score is elapsed time. Standard implementations guarantee the first click is safe (some guarantee its whole neighbourhood is safe) by relocating mines.

## Structure (one line each)
- **Turn structure:** real-time single-player (no turns); multiplayer variants are simultaneous time-trials on the same seed or alternating clicks on one shared board
- **Hidden information:** hidden mine layout (from the player; known to the engine)
- **Components:** grid + mine count. **Three standard difficulty grids:** Beginner 9×9 with 10 mines (older Windows: 8×8/10), Intermediate 16×16 with 40 mines, Expert 30×16 (30 wide, 16 tall) with 99 mines; plus Custom (width, height, mines). Timer, mine counter. No cards, dice or tokens.
- **Player interaction:** none (solitaire); in shared-board race variants, indirect (racing the clock / claiming cells)
- **Elimination:** yes — clicking a mine ends the game immediately
- **Scoring / win:** win = all safe cells opened; score = time (lower is better); no points
- **Teams / roles:** none
- **Content needs:** none (procedurally generated boards)

## Complexity
1 — three rules: numbers count adjacent mines, zero flood-fills, hit a mine and you lose.

## Unusual mechanics
- Real-time, click-driven grid interaction with two click types (open vs flag) and chording; needs a grid widget, not cards.
- Flood-fill auto-reveal on zeros.
- First-click-safe mine placement (mines are placed after the first click, or relocated).
- Some positions are provably guess-forced (no deduction possible); a "no-guess" generator is an optional engine feature.
- Multiplayer only exists as a layer on top (shared seed race, alternating-click, or split-board variants) — the base game has no player interaction.
