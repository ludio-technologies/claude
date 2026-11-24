# High Society
- **Also known as:** Die Bosse (a much earlier Knizia relative); editions by Ravensburger (1995), Überplay, Gryphon, Osprey (2018), Eagle-Gryphon
- **Designer / Publisher / Year:** Reiner Knizia / Ravensburger 1995; current Osprey Games 2018
- **Players:** 3–5 (best at: 4–5)
- **Playtime:** 15–30 minutes
- **BGG weight:** 1.68 / 5
- **Rules source:** https://www.ospreypublishing.com/media/1fohbutt/hisoc_rulebook_for_web.pdf — `OFFICIAL PDF`
- **Saved as:** research/cards/high-society.rules.pdf

## Core loop
Each player holds an identical secret hand of 11 money cards (1, 2, 3, 4, 6, 8, 10, 12, 15, 20, 25 = 106 total) that are never replenished. Each round one status card is flipped and auctioned: in clockwise order a player either raises (laying more money cards face-up in front of them so their visible total beats the current high bid; cards already laid cannot be taken back) or passes (taking all their laid money back into hand and dropping out). The last player standing pays their laid money (discarded face-down) and takes the card. When the card is a disgrace card the auction inverts: the first player to pass takes the card and keeps their money, everyone else loses what they laid out. The game ends instantly when the fourth dark-green card (3 prestige + Scandale) is revealed; it is not auctioned. Then the player(s) with the least money left are cast out; among the rest, highest status wins: sum of luxury card values, x2 per prestige card, -5 for Passé, halved for Scandale (Faux Pas forces discarding one luxury card when taken).

## Structure (one line each)
- **Turn structure:** sequential clockwise bidding within each auction; rounds are one card each
- **Hidden information:** hidden hand (remaining money); everything else public
- **Components:** 16 status cards (10 luxury valued 1–10, 3 prestige "x2", 3 disgrace: Faux Pas, Passé -5, Scandale ½) + 5 identical sets of 11 money cards (1,2,3,4,6,8,10,12,15,20,25)
- **Player interaction:** open-outcry auction, reverse auction for disgrace cards, bluff/attrition on money
- **Elimination:** no during play; end-game "cast out" of the poorest player(s) from winning
- **Scoring / win:** status = sum luxury x 2^prestige, -5 Passé, ÷2 Scandale; game ends when 4th green card flips; poorest player cannot win; tiebreak most money, then highest single luxury card
- **Teams / roles:** none
- **Content needs:** none (16 card faces)

## Complexity
2 / 5 — one auction rule, one inverted auction rule, one end trigger; the only teaching points are "you can't take laid money back until you pass" and the cast-out rule.

## Unusual mechanics
- Reverse auction: first to pass *takes* the card, others lose their bids.
- Money bid is laid face-up incrementally and returned to hand on passing (partial-bid state per player must be tracked).
- Faux Pas can be a deferred penalty (discard the *next* luxury card acquired).
- Immediate game end on a card reveal without auctioning it.
