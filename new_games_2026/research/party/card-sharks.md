# Card Sharks (US game show format)
- **Also known as:** Play Your Cards Right (UK), Card Sharks (1978–81 NBC, 1986–89 CBS/syndicated, 2001, 2019–21 ABC); home versions by Milton Bradley (1978) and Endless Games (2004); mechanic is the folk card game Acey-Deucey / In-Between / "higher or lower"
- **Designer / Publisher / Year:** created by Chester Feldman / Mark Goodson–Bill Todman Productions (rights now Fremantle) / 1978
- **Players:** 2 contestants (head-to-head) + host; digital: 2 (or 2 teams)
- **Playtime:** ~20 min per match (one half-hour episode)
- **BGG weight:** n/a (game show; BGG home-game entries exist but unrated)
- **Rules source:** https://en.wikipedia.org/wiki/Card_Sharks — `PUBLIC SUMMARY` (format is a licensed TV property; no rulebook; also https://gameshows.fandom.com/wiki/Card_Sharks)
- **Saved as:** research/party/card-sharks.rules.md

## Core loop
Two contestants each have a face-down row of oversized playing cards (5 in 1978–89, 7 in most later versions, 10 in the 2019 season 1) dealt from their own 52-card deck. **Control question:** a survey question asked of 100 people in a group ("We asked 100 nurses…how many said yes?"); contestant A states a number 0–100, contestant B says *higher* or *lower*; whoever is right takes control. The controller sees their base card, may swap it for the next card off their deck (only right after winning the question), then calls higher/lower on each successive card (ace high; a tie = wrong). Each correct call reveals the next card; a wrong call discards the progress of that run back to the base card and passes play to the opponent, who plays their own row from their base card. The controller may **freeze** after any correct call to keep progress and end the turn (the frozen card becomes the new base). First to clear their whole row wins the game; matches were best-of-3 games (rows of 3 in game 3) with a cap of 4/4/3 questions per game, the last question of a game being *sudden death* (winner may play or pass; any wrong call loses the game). **Money Cards** bonus: a 7-card pyramid-like layout (3+3+1) with a $200 stake, wager (min $50) before each higher/lower call, +$200 stake refill after each row, last card the "Big Bet" (≥ half your bank); bust on row one gets a $200 restart, later busts end the round.

## Structure (one line each)
- **Turn structure:** sequential: toss-up question (A guesses number, B says higher/lower) → controller plays card run → pass on a miss
- **Hidden information:** face-down card rows (revealed progressively); survey answers unknown to both
- **Components:** 2 decks of 52 standard playing cards (ranks 2–A, ace high, suits irrelevant); card row of 5/7; survey question bank (question + integer answer 0–100); Money Cards board of 7 cards; cash bank
- **Player interaction:** higher/lower duel on the opponent's number, control passing on misses, freeze/pass decisions, wagering (bonus)
- **Elimination:** no (loser of the match leaves the show; per game, no)
- **Scoring / win:** game won by clearing your row; match best-of-3 (or single game with 5-question cap in 2019); winner plays Money Cards for cash (max $28,800 original, $640,000 in 2019)
- **Teams / roles:** none (2019 briefly used "champion vs challenger"); host asks questions
- **Content needs:** survey questions with numeric answers (~5 per game; the show used surveys of 100 people; 1986+ also "educated guess" trivia with numeric answers and percentage questions in 2019)

## Complexity
2 — higher/lower is instant; the freeze, base-card swap, sudden-death and Money Cards wagering rules take a paragraph each.

## Unusual mechanics
- Two independent per-player rows of face-down cards revealed left-to-right with "progress reset on miss" and a "freeze" checkpoint.
- Control is decided by a numeric-estimate duel (one player names a number, the other says higher/lower) — the same shape as the "Bigger or Smaller" / Fermi format.
- Money Cards: cascading wager with minimums, forced Big Bet ≥ half bank, and a bust-restart rule.
- Ties on rank count as a loss; card swap option only immediately after winning a question.
- Requires a bank of survey questions with numeric answers (content, not engine).
