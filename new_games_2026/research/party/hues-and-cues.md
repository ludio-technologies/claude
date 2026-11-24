# Hues and Cues
- **Also known as:** — (family: Hues and Cues Deluxe; localized editions by CMON, Grok Games)
- **Designer / Publisher / Year:** Scott Brady / The Op (USAopoly) / 2020
- **Players:** 3–10 (best at: 6–8)
- **Playtime:** 30 min
- **BGG weight:** 1.05 / 5 (BGG 302520)
- **Rules source:** https://fgbradleys.com/wp-content/uploads/Hue_and_Cues_Rules.pdf — `OFFICIAL PDF` (The Op rule sheet, 4 pp.; also mirrored on manua.ls and BGG files)
- **Saved as:** research/party/hues-and-cues.rules.pdf

## Core loop
The board is a 30×16 grid of 480 colour swatches with letter/number coordinates. Each round one player is the cue giver: they draw a card (4 colours with coordinates), pick one, and give a **one-word** cue (no basic colour names, no "light/dark", no board coordinates, no objects in the room). Going clockwise, every other player places one of their two pieces on a swatch. The cue giver then gives a **two-word** cue (or may pass to lock in a good first result), and players place their second piece counter-clockwise; each swatch may hold only one piece. The cue giver reveals the target by dropping a 3×3 scoring frame centred on it: exact swatch 3 pts, elsewhere inside the frame 2 pts, ring just outside the frame 1 pt; the cue giver scores 1 pt per piece inside the frame (max 9). Cue giver rotates; game ends after each player has been cue giver twice (4–6 players) or once (7+); highest score wins, ties to the most recent cue giver.

## Structure (one line each)
- **Turn structure:** sequential within a round (clockwise for guess 1, counter-clockwise for guess 2); rounds rotate the cue giver
- **Hidden information:** hidden target colour (cue giver only) until reveal
- **Components:** 1 board (480 colour swatches, 30 columns × 16 rows, coordinates A–P × 1–30), 100 colour cards (4 colours each = 400 prompts), 30 pieces (3 per player colour × 10), scoring frame (3×3 window), score track
- **Player interaction:** communication-limited clue giving; blocking (one piece per swatch)
- **Elimination:** no
- **Scoring / win:** points per round as above; game ends after fixed number of cue-giver rounds; highest total wins
- **Teams / roles:** rotating cue giver
- **Content needs:** the colour board itself (480 hues) and 100 cards of 4 coordinates each (colour prompts, not text)

## Complexity
1 — one-word cue, two-word cue, place pieces, drop the frame.

## Unusual mechanics
- The "deck" is a **continuous colour grid** — the engine must render a 480-swatch board with colour-accurate rendering (screen calibration matters; the physical game relies on everyone seeing the same print).
- Word-cue legality rules (no colour words, no positional references) are social, not enforced.
- Placement order alternates direction (clockwise then counter-clockwise) to balance turn-order advantage.
- Proximity scoring via a 3×3 frame plus an outer 5×5 ring (Chebyshev distance 0/1/2 → 3/2/1 pts; edge targets truncate the frame).
- Cue giver may pass the second cue to freeze the board.
