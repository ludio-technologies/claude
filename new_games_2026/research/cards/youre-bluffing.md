# You're Bluffing! (Kuhhandel)
- **Also known as:** Kuhhandel (Ravensburger 1985), Koehandel (NL), Cow Trade, You're Bluffing! (Rio Grande / Mayfair / Ravensburger EN); Kuhhandel Master (2010) is the expanded edition with Pedigree and Rat cards and a 2-tier "challenge" instead of the open auction
- **Designer / Publisher / Year:** Rüdiger Koltze / Ravensburger, 1985 (Master edition 2010, Coppenrath/Koltze)
- **Players:** 3–5 (Master: 2–6) (best at: 4–5)
- **Playtime:** 45 minutes
- **BGG weight:** 1.58 / 5 (Master ~1.9)
- **Rules source:** https://www.ultraboardgames.com/youre-bluffing/game-rules.php (Ravensburger/Rio Grande rules restated) — `PUBLIC SUMMARY` (official PDF is only in the box / on BGG file section behind login)
- **Saved as:** research/cards/youre-bluffing.rules.md

## Core loop
Ten animal quartets (Rooster 10, Goose 40, Cat 90, Dog 160, Sheep 250, Goat 350, Donkey 500, Pig 650, Cow 800, Horse 1000) are shuffled face-down; each player starts with 90 in money cards (2×0, 4×10, 1×50). On your turn choose one action. AUCTION: flip the top animal; all other players openly outbid each other (auctioneer may not bid); when bidding stops the high bidder pays the auctioneer — but the auctioneer may instead pay that bid to the high bidder and keep the animal. No change is given, so bids are effectively in the denominations you hold; if you can't pay, show your money and re-run the auction without you. Each time a Donkey is flipped every player first receives new money from the bank (50 / 100 / 200 / 500 for the 1st–4th donkey), then the donkey is auctioned. COW TRADE: pick another player who owns animals of a type you also own; put a face-down money offer on the table (may be all zeros, or bluffed thin). They either accept (hand over their animal(s) for your money) or counter with their own face-down offer; offers are swapped, and whoever received *more* hands over the animal(s) — both keep the money received. Ties: A re-offers; second tie means B gives the animal free. If both hold a pair the trade is for both pairs; otherwise one card. When the deck runs out, trading becomes compulsory until every type is a complete quartet. Score: each complete quartet is worth the animal's face value; sum then multiply by the number of quartets you hold. Money is worth nothing.

## Structure (one line each)
- **Turn structure:** sequential; auction bidding is open-outcry/real-time among non-auctioneers; cow-trade offers are simultaneous secret reveals
- **Hidden information:** hidden hand (money cards); secret bids in cow trades
- **Components:** 40 animal cards (10 types × 4, values 10–1000); 55 money cards in 0, 10, 50, 100, 200, 500 (only 0/10/50 in starting hands; 100/200/500 enter via donkeys)
- **Player interaction:** open auction with auctioneer buy-back, bluffing sealed-bid duels, forced trading endgame
- **Elimination:** no
- **Scoring / win:** sum of face values of completed quartets × number of quartets; ends when deck empty and all quartets completed
- **Teams / roles:** none
- **Content needs:** none (10 animal images)

## Complexity
2 / 5 — two actions; the only subtleties are the auctioneer buy-back, no-change payments, and the tie rules in cow trades.

## Unusual mechanics
- Open-outcry, unordered auction among all non-auctioneer players (needs a structured bid round or real-time bidding UI).
- "No change" payment: bids are paid in whole cards, so a bid of 30 may cost a 50 card; hands are physical denominations, not a numeric balance.
- Auctioneer's right to match the winning bid and keep the card.
- Secret simultaneous money offers with bluffing (0-value cards, empty offers) and a two-step tie-break.
- Compulsory trading phase after the deck empties; skip players holding only complete sets.
- Master edition adds Rat cards (negative sets passed via face-down bids), Pedigree cards (+250 per matching set) and a challenge/counter-bid mechanism replacing the open auction — treat as a variant.
