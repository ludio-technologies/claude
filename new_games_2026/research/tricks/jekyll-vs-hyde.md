# Jekyll vs. Hyde
- **Also known as:** Jekyll vs. Hyde: A Trick-Taking Game; standalone sequel "Jekyll & Hyde vs Scotland Yard" (2023)
- **Designer / Publisher / Year:** Geonil / Mandoo Games (25th Century Games in US) / 2021
- **Players:** 2 (best at: 2)
- **Playtime:** 20–30 min
- **BGG weight:** 1.86 / 5
- **Rules source:** https://cdn.1j1ju.com/medias/95/6b/86-jekyll-vs-hyde-rulebook.pdf (mirror of the official English rulebook) — `OFFICIAL PDF`
- **Saved as:** research/tricks/jekyll-vs-hyde.rules.pdf

## Core loop
Asymmetric two-player trick-taker over 3 rounds. Each round deal 10 cards each from the 25-card deck (5 set aside), then exchange 1/2/3 cards face-down (round 1/2/3; if you hold 2+ Potions you must pass at least one). Play 10 tricks: leader plays any card; follower must follow colour (or play a Potion); if a Potion is led the leader names a colour the follower must play. Same colour: higher number wins. Different colours: the higher-RANKED colour wins regardless of number — and colour rank is set dynamically each round by order of first appearance (first colour played is lowest, second middle, third highest). A Potion triggers an effect based on the opponent's colour (Pride: winner steals a trick; Greed: swap 2 cards; Wrath: reset colour ranks), then highest number wins. After the round, move the Identity marker toward Hyde by |Jekyll tricks − Hyde tricks|. Hyde wins instantly if the marker reaches the last (10th) space; Jekyll wins if he survives three rounds. "Return match" variant: play twice with swapped roles, Hyde scores spaces gained.

## Structure (one line each)
- **Turn structure:** sequential (alternating), simultaneous card exchange at round start
- **Hidden information:** hidden hand
- **Components:** 25 cards = 21 Evil cards in 3 colours (Pride/purple, Greed/green, Wrath/red) numbered 1–7, plus 4 Potion cards (numbered with "+", e.g. 2+, treated as half-steps and colourless); board with 10-space Identity track and 3 colour-rank slots; Identity marker; 3 colour tokens
- **Player interaction:** trick-taking, card passing, asymmetric duel
- **Elimination:** no
- **Scoring / win:** track moves by trick differential each round; Hyde wins on reaching the end, Jekyll wins by surviving 3 rounds
- **Teams / roles:** fixed asymmetric roles (Jekyll vs Hyde)
- **Content needs:** none

## Complexity
2 — one twist (dynamic colour ranking) and three Potion effects; explained in ~3 minutes.

## Unusual mechanics
- Colour rank order is determined during play by order of first appearance and can be reset by a Potion effect — engine needs a mutable suit-ranking state.
- Follower may substitute a Potion for a required colour; a led Potion requires the leader to *announce* a colour (a declared-suit input).
- "+" half-step values (2+ beats 2, loses to 3).
- Trick-stealing effect (Pride potion) moves a previously won trick between players.
- Jekyll loses ground even when winning more tricks (absolute differential moves the marker one way).
