# Codex Naturalis
- **Also known as:** CODEX: Naturalis; on Board Game Arena
- **Designer / Publisher / Year:** Thomas Dupont / Bombyx, 2020
- **Players:** 2–4 (best at: 2–3)
- **Playtime:** 20–30 minutes
- **BGG weight:** 1.90 / 5
- **Rules source:** https://studiobombyx.com/en/jeu/codex-naturalis-2/ (official page); PDF mirror https://cdn.1j1ju.com/medias/a7/d7/66-codex-naturalis-rulebook.pdf — `OFFICIAL PDF`
- **Saved as:** research/cards/codex-naturalis.rules.pdf

## Core loop
Each player starts with one Starter card (either face) in front of them, a hand of 2 Resource + 1 Gold card, and picks 1 of 2 dealt secret Objective cards; 2 common Objectives are face-up. Four cards (2 Resource, 2 Gold) sit face-up beside two draw decks. On your turn: (1) play one hand card into your personal grid so it covers one or more visible corners of cards already there — never two corners of the same card, and only onto corners that are not "hidden" (marked) — thereby hiding the covered symbols; you may play any card face-down as a plain resource card with 4 blank corners and a central permanent resource of its kingdom; Gold cards can only be placed if the required resources are currently visible in your area and score 3–5 points or per-object / per-covered-corner points; (2) draw a card from the four face-up cards (refilled) or from either deck. Points from placements are scored immediately on a track; when a player reaches 20 or both decks run out, finish the round then everyone gets one final turn. Add Objective points (2 common + your secret: sets of resources/objects, or colour/direction patterns of cards in your grid); most points wins, tiebreak most objective points.

## Structure (one line each)
- **Turn structure:** sequential clockwise; play then draw; end-trigger followed by a final full round
- **Hidden information:** hidden hand (3 cards), secret objective (1 of 2 dealt), face-down decks; play areas fully public
- **Components:** 6 Starter cards, 40 Resource cards, 40 Gold cards (4 kingdoms: Plant/Animal/Fungi/Insect; objects: Quill/Inkwell/Manuscript; corners visible or hidden), 16 Objective cards, 9 tokens, score track 0–29
- **Player interaction:** indirect (racing to 20, drafting from the shared face-up market)
- **Elimination:** no
- **Scoring / win:** immediate card points + end objectives; trigger at 20 points or empty decks
- **Teams / roles:** none
- **Content needs:** none (card art; ~100 unique card faces)

## Complexity
2.5 / 5 — placement rule takes a minute to grasp (corner-covering, hidden corners, face-down play); objective patterns and Gold prerequisites need one demo.

## Unusual mechanics
- Spatial tableau: cards are placed corner-to-corner on a diagonal lattice, each card touching up to 4 neighbours by corners only; the engine must track visible vs covered corners and pattern shapes (diagonal lines, L-shapes of specific colours).
- Double-faced cards: any card may be played face-down as a generic resource card.
- Conditional placement legality based on current visible symbol counts.
- Resources are "held" only while their symbol is visible; covering them later removes them (dynamic inventory).
