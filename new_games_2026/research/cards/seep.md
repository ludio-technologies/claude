# Seep (Sweep)
- **Also known as:** Sip, Siv, Shiv, Sweep, "Clearance" (the user's remembered name); Indian/Pakistani fishing game in the Casino family. Two rule families: the 100-point North-Indian game (chosen here) and the 30-point Punjabi game (noted below).
- **Designer / Publisher / Year:** traditional (public domain), India/Pakistan; rules per pagat.com (John McLeod, informant Ankit Bhageria)
- **Players:** 4 in fixed partnerships (best at: 4); 2-player variant exists
- **Playtime:** 20–30 minutes per deal; a baazi (game) is several deals
- **BGG weight:** n/a (not meaningfully rated on BGG; comparable fishing games ~2.0)
- **Rules source:** https://www.pagat.com/fishing/seep.html — `PUBLIC SUMMARY` (traditional game; pagat is the standard reference)
- **Saved as:** research/cards/seep.rules.md

## Core loop
Standard 52 cards; play and deal counter-clockwise; partners opposite. Capture values: A=1, 2–10 face, J=11, Q=12, K=13. Deal 4 cards to the player at dealer's right and 4 face-down to the floor; that player must bid a house value 9–13 matching a card in hand (redeal if they hold nothing above 8). The floor is exposed and the bidder must play a card of the bid value to build a house of that value, capture cards totalling it, or throw it as a loose card. The dealer then deals the rest in fours (12 each; bidder has 11). Each turn you play exactly one card and do one of: (a) create/add to a house — a pile of 2+ cards summing to 9–13 that can only be captured as a unit; you must hold a card equal to the house's value and keep one until it is captured or broken; an opponent's uncemented house may be "broken" by adding a hand card that raises its value (you must hold the new value); a "cemented" (pukka) house contains two or more copies of its value and cannot be broken; only one house per value may exist and a loose card equal to a house is auto-absorbed; (b) capture — play a card and take every loose card, non-overlapping set of loose cards summing to it, and any house equal to it (capturing is compulsory for whatever matches, houses cannot be taken as part of a sum); (c) throw a loose card. Clearing the floor is a sweep (seep): +50 (25 on the very first play, 0 on the last). When hands are empty, leftover loose cards go to the team that last captured. Score: every spade at its capture value (91), the other three aces 1 each, 10♦ 6 — total 100 — plus sweeps. The deal-difference accumulates; a lead of 100+ wins a baazi and resets; a team scoring under 9 in a deal loses a baazi instantly. Losing team deals.

## Structure (one line each)
- **Turn structure:** sequential counter-clockwise; one opening bid step by the player right of dealer
- **Hidden information:** hidden hands; captured piles face-down (inspectable only until the next player plays); floor fully public including house contents
- **Components:** standard 52-card deck; the floor/layout of loose cards and houses (piles with owner tags and cemented flag)
- **Player interaction:** partnership fishing — building/breaking/cementing shared piles, compulsory capture, sweeps
- **Elimination:** no
- **Scoring / win:** 100 card points + 50-point sweeps per deal; cumulative difference to ±100 = one baazi; sub-9 deal = instant loss
- **Teams / roles:** fixed teams of 2 (partners opposite)
- **Content needs:** none

## Complexity
4 / 5 — the capture arithmetic is Casino-like, but house ownership obligations, breaking vs cementing, single-house-per-value merging, compulsory pickups and the baazi scoring make this the hardest ruleset in this batch.

## Unusual mechanics
- Floor "houses": piles with a numeric value, one or two owners, a cemented flag, and a standing obligation that an owner keeps a matching card in hand (must be validated on every play).
- Automatic merging rules (house + loose card of same value; two houses of same value → cemented).
- Compulsory capture of all matching non-overlapping subsets — the engine must enumerate subset sums and force the max legal capture, letting the player choose only among ambiguous partitions.
- Opening bid gate with redeal on a hand of all ≤8.
- Counter-clockwise play; dealer chosen by the losing side; instant-loss threshold (9 points) and cumulative-difference scoring.
- 30-point Punjabi variant: only 10♦ (12), 9♠ (9), 2♠ (1), aces (1 each) + 4 for most cards score; sweep = capture value of the card used; target lead 30; "Satthi" (all 30) worth 60.
