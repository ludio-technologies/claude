# Cryptid
- **Also known as:** —  (sequel/spin-off: Cryptid: Urban Legends, 2022, a different 2-player game)
- **Designer / Publisher / Year:** Hal Duncan & Ruth Veevers / Osprey Games / 2018
- **Players:** 3–5 (best at: 4); official 2-player variant sheet (each player runs two clues/colours)
- **Playtime:** 30–50 min
- **BGG weight:** 2.25 / 5 (BGG 246784)
- **Rules source:** https://www.ospreypublishing.com/gaming-resources-board-and-card (Cryptid Rulebook PDF; mirror used for download: https://tesera.ru/images/items/1319832/CRPT_Rulebook_for_WEB.pdf) — `OFFICIAL PDF`. 2-player variant: https://www.ospreypublishing.com/media/50in1j2t/cryptid_2player_rulesheet.pdf
- **Saved as:** research/party/cryptid.rules.pdf (+ research/party/cryptid-2p.rules.pdf)

## Core loop
A modular hex map (6 double-sided tiles, 5 terrain types: water, mountain, forest, swamp, desert; some hexes in bear or cougar territory; up to 8 structures — standing stones and abandoned shacks in 4 colours) hides exactly one hex, the cryptid's habitat. Each player holds one secret clue ("within one space of forest", "on desert or water", "within two spaces of a standing stone", advanced: "not on mountain"); the intersection of all clues is the single habitat hex. Setup: after an initial sharing where everyone places two cubes (a cube = "not here per my clue"; a disc = "could be here per my clue"), turns go clockwise. On your turn either **question** one player about a hex (they answer with a disc or cube; if a cube, you must also place a cube somewhere) or **search** a hex you believe is the habitat (you place a disc, then each other player in turn places disc or cube; the first cube stops it and you place a cube too; if everyone places a disc you have found the habitat and win). Pieces are never removed, cubes block all interaction with that hex, and you can never lie. Clues are dealt by clue books/cards or the companion app.

## Structure (one line each)
- **Turn structure:** sequential, clockwise; question/search resolution is a forced response chain
- **Hidden information:** hidden clue per player (deduced only through honest piece placement); everything on the board is public
- **Components:** 6 numbered map tiles (hex grid, 12×9 = 108 hexes total when assembled 2×3 tiles), 4 standing stones + 4 abandoned shacks (each in 4 colours), 5 sets of cubes + discs, 5 clue books, setup card deck (normal + advanced cards), 1 pawn; no dice, no timer
- **Player interaction:** interrogation / forced information reveal, misdirection (choosing which cube to place), racing to search
- **Elimination:** no
- **Scoring / win:** no points; first successful search (all players place discs) wins instantly
- **Teams / roles:** none (2p variant: each player controls two colours)
- **Content needs:** none beyond the fixed clue set (clue books enumerate all possible clues; app can generate setups)

## Complexity
3 — the turn is simple, but the clue grammar, the cube/disc placement obligations ("if they cube, you cube"), the "never interact with a cubed hex" rule and the setup lookup need the rulebook the first few games.

## Unusual mechanics
- **Hex grid** map (108 hexes) with terrain, territories and structures; distance-based clue evaluation ("within N spaces") on a hex metric.
- Deduction engine: the game needs to generate a consistent set of clues that intersect on exactly one hex (the clue books/app do this); a digital version needs the generator.
- Forced honest answers: a player's response (cube/disc) is computed from their secret clue — the engine can auto-answer, removing the human-error rule.
- Persistent placement constraints (one cube per hex, no interaction with cubed hexes, can't stack your own discs) must be validated.
- Advanced mode: negative clues ("not on forest") and all 8 structures.
