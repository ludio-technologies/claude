# The Lion's Share (working title "Shellfish")
- **Also known as:** Shellfish (working title); Lion's Share (BGG 475083, Doghalla Games, listed 2027)
- **Designer / Publisher / Year:** Robert Fisk / Doghalla Games / forthcoming — LICENSED to Ludio
- **Players:** 2–8 (BGG: 3–9)
- **Playtime:** 15–30 min
- **BGG weight:** n/a (unreleased)
- **Rules source:** working rulebook (Google Doc from the designer) — `NOT PUBLIC` (licensed)
- **Saved as:** research/party/lions-share.rules.md

## Core loop
Each player holds 6 Heist cards (1–6); every card can instead be played as a "7". Each round: everyone secretly picks a card (Pick), then the table counts 1→7 (Play). When your number is called you reveal and take the card's action — peeking at and collecting face-down money tokens from a shared pool of 10 (odd/even coloured). If two or more players reveal the same number, nobody gets the action: they enter a **Thief's Dilemma** — each secretly re-plays the card as SHARE or STEAL. All share → everyone gets the share payout for that number; exactly one steal → the thief takes the steal payout; multiple steals → the stealers get nothing and any sharers get the share payout. A "7" is a voluntary dilemma for the 7-slot money. After the round, played cards go face-down on the board in their number slot (public history), so hands shrink 6→2 over the 5 rounds. Most money wins, but the track only goes to 24: exceeding it means the Lion Boss notices and you drop to (lowest player − 1). Ties resolve with a final share/steal.

## Structure (one line each)
- **Turn structure:** simultaneous secret pick; sequential count-up reveal 1–7; simultaneous share/steal on collisions
- **Hidden information:** hidden hand (shrinking, partially public via played cards), face-down token values, secret share/steal choice
- **Components:** 48 Heist cards (8 colours × 6), 10 scoring tokens (odd 1–9 green, even 2–10 purple), score track to 24, board with token slots and a Thief's Dilemma payout area (share/steal values per number 1–7)
- **Player interaction:** collision avoidance/targeting, prisoner's-dilemma negotiation, table talk
- **Elimination:** no
- **Scoring / win:** money after 5 rounds; overflow past 24 punished; share/steal tiebreak
- **Teams / roles:** none
- **Content needs:** none (the Thief's Dilemma payout table per number is on the board — need the numbers from the designer)

## Complexity
2 — one page of rules; the only fiddly part is the 7/overflow rules.

## Unusual mechanics
- Card orientation = 1–6 vs 7 (digital: choose "play as 7" toggle).
- Simultaneous pick → sequential reveal by number; collisions trigger a nested simultaneous share/steal vote (createVote per colliding group).
- Public history of played cards per player (videobox decks).
- 2p mode with an AI opponent that reveals its card up front and always shares.
- Payout table values (share vs steal per number) are not in the doc text — ask the designer for the board.
