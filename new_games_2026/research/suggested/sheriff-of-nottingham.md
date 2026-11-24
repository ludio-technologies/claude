# Sheriff of Nottingham
- **Also known as:** Sheriff of Nottingham 2nd Edition (CMON, 2020: 6-player support, deputy variant, new art, same core); Robin Hood (original 2006 Brazilian design "Robin Hood" by Halaban & Zatz, Grow) ; "Hart an der Grenze" is a cousin design; expansion: Merry Men (2017)
- **Designer / Publisher / Year:** Sergio Halaban, André Zatz, Bryan Pope / Arcane Wonders (Dice Tower Essentials line) 2014; CMON from 2016/2020
- **Players:** 3–5 (2nd ed. 3–6; best at: 4–5)
- **Playtime:** 60 min (each player is Sheriff twice; 3-player: three times)
- **BGG weight:** ~1.68 / 5 (BGG 157969; approx., API unavailable)
- **Rules source:** https://www.ultraboardgames.com/sheriff-of-nottingham/game-rules.php (full transcription of the 1st-edition rulebook) — `PUBLIC SUMMARY`. Official PDF exists on BGG (filepage 106282, login-gated) and arcanewonders.com uploads were 404/500 at fetch time.
- **Saved as:** research/suggested/sheriff-of-nottingham.rules.md

## Core loop
Everyone starts with 50 gold and 6 Goods cards; one player holds the Sheriff marker. Each round has five phases. **Market**: each merchant (not the Sheriff), clockwise from the Sheriff's left, may discard up to 5 cards and draw back to 6 from the draw pile or the tops of either of two face-up discard piles (discards first, then draw pile). **Load**: all merchants simultaneously put 1–5 cards into their snap-shut Merchant Bag. **Declaration**: each merchant hands over the bag and declares its contents — exactly the true *number* of cards, but a single *type*, and it must be a Legal Good ("four Chickens"); lying about type is the whole game. **Inspection**: the Sheriff, in any order, either opens a bag or hands it back unopened; before deciding they may be offered a bribe (gold, goods from the stand, goods "in the bag", promises) and negotiate. If the bag passes, all cards enter the merchant's stand (legal face up, contraband face down). If inspected and honest, the Sheriff pays the merchant the Penalty value of every card; if inspected and dishonest, truthfully-declared cards enter, everything else is confiscated to a discard pile and the merchant pays the Sheriff each confiscated card's Penalty. **End of round**: Sheriff marker passes left, everyone refills to 6. After every player has been Sheriff twice (three times with 3 players), score: value of all goods in your stand (legal + contraband) + gold + King/Queen bonuses for most/second-most of each legal good (Apples 20/10, Cheese 15/10, Bread 15/10, Chickens 10/5). Most points wins; ties → most legal goods, then most contraband.

## Structure (one line each)
- **Turn structure:** mixed — Market and Declaration sequential clockwise; Load simultaneous; Inspection is the Sheriff's sequential choice with free-form real-time negotiation; Sheriff role rotates each round
- **Hidden information:** hidden hand (6 cards); hidden bag contents (1–5 cards) until passed/inspected; contraband in stands stays face down (count public, type secret) until game end
- **Components:** **216 Goods cards** (1st ed.): Legal — Apples ×48 (value 2 / penalty 2), Bread ×36 (3/3), Cheese ×36 (3/3), Chickens ×24 (4/4); Contraband — Pepper ×22 (6/4), Mead ×21 (7/4), Silk ×12 (9/4), Crossbow ×5 (9/4); Royal Goods ×12 (advanced game only, count as 2–3 of a legal good for King/Queen: Green Apples ×2 (4/4 = 2 apples), Golden Apples ×2 (6/4 = 3 apples), Gouda ×2 (6/4 = 2 cheese), Bleu Cheese ×1 (9/4 = 3 cheese), Rye ×2 (6/4 = 2 bread), Pumpernickel ×1 (9/4 = 3 bread), Royal Rooster ×2 (8/4 = 2 chickens)). 110 gold coins (1/5/20/50), Sheriff marker, 5 merchant stands, 5 snap bags; no dice or timer. (Card counts/values recalled from the 1st-ed. rulebook; verify against the physical deck.)
- **Player interaction:** bluffing/challenge (declare vs inspect), open-ended bribery and negotiation, side deals that are non-binding beyond the current inspection, take-that (confiscation)
- **Elimination:** no (a player who cannot pay a fine pays in goods; leftover debt is forgiven)
- **Scoring / win:** end-game sum of goods values + gold + King/Queen set bonuses; game ends after each player has been Sheriff 2× (3× at 3p)
- **Teams / roles:** rotating Sheriff role (does not trade that round; earns only from bribes/fines)
- **Content needs:** none (fixed deck)

## Complexity
2 — the round structure is five phases and the honest/dishonest inspection outcomes take a minute, but the core "declare one type, sheriff opens or takes a bribe" is instant; King/Queen bonuses and Royal Goods are the only bookkeeping.

## Unusual mechanics
- **Free-form negotiation/bribery** — bribes can be any mix of gold, stand goods, bag goods and *promises*; a digital version needs a structured offer (gold + selected cards) plus chat, and a rule for the non-binding "future favours".
- **Declaration is a constrained statement, not a card play**: (count = true bag size, type ∈ 4 legal goods) — needs a small declaration UI and a truth check per card on inspection.
- **Partial truth resolution**: on inspection, cards matching the declared type enter the stand even if the bag was "a lie"; mismatched cards are confiscated with per-card penalties — computed per card, not per bag.
- **Two discard piles** that are public and drawable from the top down, with "discards before draw pile" ordering.
- **Sheriff pays out** on honest inspections (negative-sum for the Sheriff), and the Sheriff sits out the trading phases.
- Royal Goods count as multiples of a legal good for the King/Queen majority but as one card; contraband stays face-down with a public count.
- **Payment in kind**: debts unpayable in gold are paid in stand goods (legal first, then revealed contraband) with no change given.
