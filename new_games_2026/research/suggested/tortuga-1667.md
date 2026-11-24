# Tortuga 1667
- **Also known as:** Dark Cities Series Vol. 2 (after Salem 1692, before Deadwood 1876); Tortuga 1667 Deluxe Edition (2022: metal treasure, 9 custom pawns, adds Mermaid and Spanish loyalty types); print-and-play edition
- **Designer / Publisher / Year:** Travis Hancock (art Sarah Keele) / Facade Games / 2017 (Kickstarter Jan 2017)
- **Players:** 2–9 (best at: 5–7; 2–3 player games remove Albatross cards and give 2 actions per turn at 2p)
- **Playtime:** 20–40 min
- **BGG weight:** ~1.62 / 5 (BGG 218530; approx., API unavailable)
- **Rules source:** https://facadegames.com/files/rulebooks/tortuga-1667-rulebook-english.pdf — `OFFICIAL PDF` (publisher hosts 10 languages + Deluxe rulebook at https://facadegames.com/products/tortuga-1667)
- **Saved as:** research/suggested/tortuga-1667.rules.pdf (+ .rules.txt)

## Core loop
Players are dealt secret **Loyalty** cards — British or French teams, plus one **Dutch** loner in odd-player games (2p: 1B/1F; 3p: 1B/1F/1D; 4p: 2/2; 5p: 2/2/1D; 6p: 3/3; 7p: 3/3/1D; 8p: 4/4; 9p: 4/4/1D). Pawns are drawn blind from a pouch and placed alternately on two ships, the **Flying Dutchman** and the **Jolly Roger**; position in line defines your role: front = **Captain**, second = **First Mate**, last = **Cabin Boy**, and the highest-ranked pawn on the island of **Tortuga** is its **Governor**. Setup: 4 treasure on the Spanish Galleon, 1 in each team's area on Tortuga, 1 to each captain (placed in either the British or French hold of their ship). Each player holds 3 **Vote cards**. On your turn take exactly one action: (all) secretly view 2 of the 5 face-down Event cards; reveal 1 Event card and resolve it; force another player to blind-choose and reveal one of 2 Event cards; or move to/from a Rowboat (two moves to change location); (Captain) call an **Attack** or maroon any crewmate to Tortuga; (First Mate) call a **Mutiny**; (Cabin Boy) shift 1 treasure on your ship from one team's hold to the other; (Governor) call a **Brawl**. Votes: each participant plays 1 Vote card face down plus 1 blind card from the Vote deck; shuffle and reveal. **Attack** (whole ship): needs ≥1 Cannon and ≥1 Torch not cancelled by a Water → take 1 treasure from the Galleon (or, once it is empty, from the other ship) into either hold of your ship. **Mutiny** (ship minus captain): majority Skulls → captain marooned to Tortuga; Helm majority or tie → nothing. **Brawl** (Tortuga only): majority British/French flags → both Tortuga treasures to that team's area; tie → one each. Revealed Event cards are replaced from the deck; when the deck is exhausted the last 5 are reshuffled and the **Spanish Armada** card (seeded at the bottom) will be among them. The instant it is revealed, the team with more total treasure (both ships' holds + Tortuga areas) wins; the Dutch player wins a tie in odd games, and even-player ties continue with a rebuilt deck until a team leads.

## Structure (one line each)
- **Turn structure:** sequential clockwise (1 action; 2 at 2p); votes are simultaneous face-down card plays resolved immediately; Atlantis (a Treasure Map) is an out-of-turn interrupt
- **Hidden information:** hidden role (Loyalty: British/French/Dutch, never revealed until game end); hidden hand (3 Vote cards); 5 face-down Event cards that players can privately peek at (asymmetric knowledge); votes are anonymous (shuffled with a blind deck card)
- **Components:** playing mat (2 ships × 2 holds + 5 pawn slots each, Tortuga with 5 ranked slots + British/French treasure areas, 2 Rowboats, 5 Event-card slots, Spanish Galleon); 9 Loyalty cards (4 British, 4 French, 1 Dutch); 9 Brethren of the Coast character cards + 9 matching pawns + pouch; Vote cards (each has three sections: Cannon/Torch/Water on top, British/French flag in the middle, Skull/Helm at the bottom; deck is ~30% Cannon / 30% Water / 40% Torch plus 2 double-symbol specials); Event deck — Letter of Marque ×3, Pistol ×3 (helpful), Albatross ×3, Black Spot ×3 (hurtful), Treasure Maps ×3 (Atlantis, El Dorado, Fountain of Youth), 8 starred game-changers of which 3 are used (Black Powder, Cabin Fever, Crow's Nest, Eight Bells, Facade, Pirate Code, Scurvy, Stormy Seas), Spanish Armada ×1 → 19 cards in a standard deck; 8 treasure tokens; 1 explosion token; no dice or timer (30-second timer is an optional rule)
- **Player interaction:** hidden-team social deduction, anonymous voting, marooning (take-that), open table talk about Event card positions, forcing opponents to reveal cards
- **Elimination:** no (marooned players stay in the game on Tortuga, lose Vote cards if marooned again, keep taking turns)
- **Scoring / win:** no points; team with most treasure when Spanish Armada is revealed wins; Dutch wins odd-player ties
- **Teams / roles:** hidden teams (British vs French) + optional hidden solo Dutch; positional roles (Captain / First Mate / Cabin Boy / Governor) that change as pawns move
- **Content needs:** none (fixed decks)

## Complexity
3 — the action menu is short but position-dependent, three vote types read three different sections of the same card, and the 20 Event cards each carry a paragraph of edge cases (Albatross bombs, saved Letters of Marque, Atlantis timing).

## Unusual mechanics
- **Positional roles derived from a queue**: rank on a ship/island is a physical line; marooning/joining shifts everyone's roles — needs an ordered-list model per location with a 5-pawn cap, plus 1-pawn Rowboats as a transit buffer.
- **Multi-section vote cards**: one card, three independent symbols, only one section counts depending on vote type; a blind card from the deck is always added and the pool is shuffled for anonymity.
- **Peekable face-down public cards**: private "view 2" information plus "force another player to blind-reveal" — asymmetric knowledge over shared hidden state; players may keep written notes (rulebook explicitly allows).
- **Hand attrition as punishment**: being marooned while already on Tortuga discards a random Vote card permanently.
- **Persistent held Event cards** (Albatross, Letter of Marque, Treasure Maps, Pirate Code) with triggered/interrupt effects (Atlantis before any turn, Fountain of Youth cancels a marooning, El Dorado plays 2 votes).
- **Loyalty swap** (Cabin Fever) can change a player's hidden team mid-game; Crow's Nest lets a player search and stack the Vote deck.
- Table-talk rule: open verbal communication allowed, no whispers/notes/texts; no take-backs once an action is named.
- Deck-exhaustion end trigger with a guaranteed-last card, then a fixed 5-card endgame with no replacement.
