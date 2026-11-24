# Klondike Solitaire
- **Also known as:** Solitaire (US), Patience (UK), American Patience, historically Canfield; Microsoft Solitaire; variants Agnes, Easthaven, Westcliff, Somerset, Thumb and Pouch, Double Klondike
- **Designer / Publisher / Year:** traditional (public domain); first printed as "Seven-Card Klondike" in Hoyle's Games 1907; popularised by Windows 3.0 (1990)
- **Players:** 1 (competitive "Double Solitaire" / race variants exist)
- **Playtime:** 5–10 minutes
- **BGG weight:** 1.20 / 5 (BGG "Solitaire")
- **Rules source:** https://en.wikipedia.org/wiki/Klondike_(solitaire) — `PUBLIC SUMMARY` (traditional; Wikipedia gives the standard Hoyle rules and the common draw variants)
- **Saved as:** research/cards/klondike.rules.md

## Core loop
Deal a tableau of 7 columns, column i holding i cards with only the top card face-up (28 cards); the remaining 24 form the face-down stock. Four foundations start empty and are built up by suit from Ace to King. Moves: turn cards from stock to a waste pile (standard: three at a time with unlimited passes; common alternatives: one at a time, or limited to 1 or 3 passes); play the top waste card, or any face-up tableau card, to a foundation (next rank of its suit) or onto a tableau column whose exposed card is one rank higher and the opposite colour; a run of face-up cards may move together as a unit onto a matching card; when a column's face-up cards are all moved away, flip its next face-down card; only a King (or run headed by a King) may fill an empty column; cards may be moved back from foundation to tableau if desired. Win by getting all 52 cards onto the foundations; the game is lost when no useful move remains. Realistic win rates ~40–45% for draw-three with skilled play, ~50%+ for draw-one; theoretical upper bound ~82% (with perfect information).

## Structure (one line each)
- **Turn structure:** single player, untimed sequential moves (timed/scored modes are digital conventions: Microsoft "standard" scoring 10 per foundation card, 5 per stock-to-tableau, −15 per foundation-to-tableau, −20 per recycle in draw-three)
- **Hidden information:** face-down tableau cards and stock order (player-only game, so effectively "unknown" rather than hidden from opponents)
- **Components:** standard 52-card deck; layout of stock, waste, 4 foundations, 7 cascading columns
- **Player interaction:** none (Double Solitaire: two players share foundations and race, or compare finishing time/score)
- **Elimination:** no
- **Scoring / win:** win = all cards on foundations; optional point/time scoring; "Vegas" scoring pays $5 per foundation card against a $52 buy-in
- **Teams / roles:** none
- **Content needs:** none

## Complexity
1 / 5 — universally known; the only choices are draw-one vs draw-three and pass limits.

## Unusual mechanics
- Cascading tableau where partial runs move as units and face-down cards flip on exposure (column-of-stacks data model rather than flat hands).
- Stock/waste recycling with configurable draw count and pass limits.
- Solo game: multiplayer adaptation needs a race or shared-foundation variant (Double Solitaire) or a synchronous same-seed competition.
