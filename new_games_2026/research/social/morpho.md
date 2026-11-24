# M.O.R.P.H.O.
- **Also known as:** MORPHO; Kickstarter 2022 (Ice Makes, "the social deduction game for 3-9 players")
- **Designer / Publisher / Year:** Jeffrey CCH / Ice Makes (Hong Kong) / 2023
- **Players:** 3–9 (best at: 5; recommended 4–9). 3–6 players hold 2 ID cards each; 7–9 hold 1
- **Playtime:** 20–30 minutes
- **BGG weight:** 2.00 / 5 (only 2 votes — n/a in practice)
- **Rules source:** https://c.tabletopia.com/games/morpho/rules/morpho-rulebook/en (publisher rulebook hosted by Tabletopia; BGG also has "draft rulebook v1.3"). `OFFICIAL PDF`
- **Saved as:** research/social/morpho.rules.pdf

## Core loop
Each player is dealt 2 hidden ID cards (1 in 7–9p) from a known distribution shown by face-up indication tiles; one spare ID sits face-down in the middle. On your turn take ONE action: **Investigate** (secretly look at one ID card that is not adjacent to you), **Change Job** (blind-swap one of your IDs with the middle card), or **use an active ability** (reveal the ID, then act; not allowed on turn 1). Each ID has its own win condition: Leader (3VP) wins by correctly naming the Technician ("Activate Mission") or if all Killers are eliminated; Killers (3VP) win if the mission fails or the Leader is eliminated (Snipe eliminates an unguarded ID; Block breaks adjacency); Bodyguards (2VP) win with team Morpho and passively Guard neighbours; Technician (3VP) has no ability; Deserters (3VP) win alone by revealing that *all* their IDs are Deserters and not being Intercepted. A round ends the moment any win condition is met; that player scores the VP on the card. Rounds repeat until someone reaches 10 VP; most VP wins. Expert mode adds one random "Unknown" ID (Outsiders/Aliens: Extremist, Spy, Investor, Mercenary, Psionics, Cyborg, Parasite) with exotic conditions.

## Structure (one line each)
- **Turn structure:** sequential, clockwise; passive abilities trigger as interrupts
- **Hidden information:** hidden role (your own IDs are known to you; others' are not), hidden objective per ID, one face-down spare card
- **Components:** 21 ID cards, 21 matching indication tiles, 36×1VP + 12×5VP tokens, 2 block tokens, 1 Psionics/body-swap token, red+blue investor tokens, first-player token, 9 reference sets
- **Player interaction:** deduction, bluffing, direct attack (Snipe/Assassinate eliminate IDs), timing races
- **Elimination:** partial — an ID can be eliminated; a player with no IDs left sits out the round (never the game)
- **Scoring / win:** VP per round to whoever fulfils an ID's condition; game ends at 10+ VP, most VP wins (tiebreak: most VP last round)
- **Teams / roles:** hidden, shifting teams (Morpho vs Killers vs lone Deserters); a player's two IDs may *conflict* (e.g. Morpho + Killer), disabling both abilities and scoring
- **Content needs:** none

## Complexity
3 — simple action menu, but ~12 IDs with asymmetric win conditions, conflict rules, adjacency/blocking geometry and "ask neighbours for passive triggers" etiquette.

## Unusual mechanics
- Two identities per player with a **conflict** matrix that nullifies a player's powers
- Adjacency is card-level, not player-level (you cannot investigate the two ID cards adjacent to you; Block tokens remove adjacency)
- Blind swap with a shared face-down middle card
- Mandatory passive reveals ("if a neighbour is Sniped you *must* reveal Bodyguard") — engine must prompt the right players at the right moment without leaking who has a passive
- Some abilities enumerate guesses card-by-card with immediate reveal (Spy Report, Psionics Perceive)
- Round can end with nobody able to win (no score)
