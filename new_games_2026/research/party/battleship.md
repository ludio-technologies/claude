# Battleship
- **Also known as:** Battleships, Sea Battle, Salvo (the classic pencil-and-paper form); Hasbro/Milton Bradley plastic edition (1967 →)
- **Designer / Publisher / Year:** public-domain pencil-and-paper game (attributed to Clifford Von Wickler, c. 1931 as "Salvo") / Milton Bradley → Hasbro / 1967 (plastic peg edition)
- **Players:** 2 (best at: 2)
- **Playtime:** 20–30 min
- **BGG weight:** 1.19 / 5 (BGG 2425)
- **Rules source:** https://www.hasbro.com/common/instruct/battleship.pdf — `OFFICIAL PDF` (Hasbro instruction sheet; 3 pages, scanned image PDF so no text layer)
- **Saved as:** research/party/battleship.rules.pdf

## Core loop
Each player secretly places 5 ships on their own 10×10 grid (columns A–J, rows 1–10), each ship occupying a straight horizontal or vertical run of cells, no overlaps. Players alternate calling one coordinate ("B-7"); the defender must answer "hit" or "miss", and announces "you sank my <ship>" when a ship's last cell is hit. Each player tracks their own shots on a second 10×10 tracking grid with white (miss) and red (hit) pegs. The first player to sink all 5 enemy ships wins. **Salvo variant** (the "classic salvo rules" asked for): each turn a player fires a salvo of N shots at once, where N = number of their own ships still afloat (5 at start); the defender reports the hits per ship type without saying which shot hit which; ships shrink your firepower as they sink, so the game accelerates.

## Structure (one line each)
- **Turn structure:** sequential, alternating (setup phase is simultaneous and secret)
- **Hidden information:** hidden ship placement (each player's own grid); nothing else
- **Components:** two 10×10 grids per player (ocean grid + tracking grid); 5 ships — Carrier (5 cells), Battleship (4), Cruiser (3), Submarine (3), Destroyer (2) = 17 hit cells; red/white pegs; no cards, no dice
- **Player interaction:** direct attack (calling coordinates); pure deduction after hits
- **Elimination:** no (one loser at game end)
- **Scoring / win:** no points; win by sinking all 5 enemy ships (17 hits). Salvo variant: same win, shots per turn = ships afloat
- **Teams / roles:** none
- **Content needs:** none

## Complexity
1 — explain in 30 seconds; the only rules are ship placement constraints, hit/miss/sunk reporting, and (salvo) shots-per-turn = ships afloat.

## Unusual mechanics
- Two grids per player: a private board (ships) and a public/tracking board (shots). A digital engine needs a private 10×10 state per player plus a shared shot log.
- Salvo variant: multiple simultaneous shots per turn, with hit reports that are aggregated (defender says "two hits: carrier and destroyer" but not which coordinate).
- Otherwise trivially digitizable (Hasbro's own electronic versions exist).
