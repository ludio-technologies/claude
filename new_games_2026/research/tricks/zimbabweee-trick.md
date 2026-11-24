# Zimbabweee Trick
- **Also known as:** ジンバブエトリック (Kentaiki, Tokyo Game Market spring 2019); rethemed English edition "Inflation!" (New Mill Industries, 2023/24). BGG entry now titled Inflation! (id 282255). Featured on Taylor's Trick-Taking Table: https://www.youtube.com/watch?v=WtoHPQZkXW8
- **Designer / Publisher / Year:** Taiki Shinzawa / Kentaiki (New Mill Industries) / 2019
- **Players:** 3–4 (best at: 4)
- **Playtime:** 20 min
- **BGG weight:** 1.70 / 5
- **Rules source:** No official English PDF online; fullest public text: https://opinionatedgamers.com/2019/12/16/zimbabweee-trick/ and BGG description — `PUBLIC SUMMARY`
- **Saved as:** research/tricks/zimbabweee-trick.rules.md

## Core loop
Hyperinflation trick-taker with no suits. The 55-card deck has one 1, two 2s, three 3s … ten 10s; the RANK acts as the suit — if a 6 is led you must play a 6 if you have one. Played cards are never picked up: your new card is laid on top of your previous ones, splayed so the indices read as one growing number (6, then 4 → "46", then 10 → "1046"; only the last four digits count). The highest resulting number wins the trick; ties go to the later player. Each hand starts with a bid of tricks. Score 2 per trick if you hit your bid exactly, 1 per trick otherwise — but the player who won the MOST tricks in the hand scores nothing (their currency collapsed). Play a set number of hands; highest total wins.

## Structure (one line each)
- **Turn structure:** sequential trick play; bids in turn
- **Hidden information:** hidden hand; bids public
- **Components:** 55 cards numbered 1–10 with n copies of rank n (colour-coded by rank); bid markers
- **Player interaction:** trick-taking, bidding, most-tricks penalty
- **Elimination:** no
- **Scoring / win:** 2/trick on exact bid, 1/trick otherwise, 0 for the trick leader; multiple hands, high score wins
- **Teams / roles:** none
- **Content needs:** none

## Complexity
2 — one weird idea (concatenating digits) plus standard bidding.

## Unusual mechanics
- Cards persist in a per-player splayed stack; the card's effective value is the concatenation of all cards played so far (mod 10^4) — a non-standard card-value function that depends on personal play history.
- Rank-as-suit following (must match number, not colour).
- Winner-of-most-tricks scores zero.
