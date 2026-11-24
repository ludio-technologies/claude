# Wheel of Fortune (game show format)
- **Also known as:** Wheel of Fortune (NBC 1975–, syndicated 1983–), Celebrity Wheel of Fortune; international versions (UK, Australia, "Koło Fortuny" PL, "Glücksrad" DE); home versions by Pressman/Milton Bradley/Endless Games; based on Hangman
- **Designer / Publisher / Year:** Merv Griffin / Merv Griffin Productions → Sony Pictures Television / 1975
- **Players:** 3 contestants (or 3 teams of 2) + host & letter-turner; digital: 2–6
- **Playtime:** ~20 min of play per episode (4+ rounds + toss-ups + bonus)
- **BGG weight:** n/a (home versions on BGG, e.g. "Wheel of Fortune" 1975 MB, weight ~1.1)
- **Rules source:** https://en.wikipedia.org/wiki/Wheel_of_Fortune_(American_game_show) — `PUBLIC SUMMARY` (licensed TV format; no rulebook; the "Wheel of Fortune LIVE!" stage rules PDF exists but covers the touring show)
- **Saved as:** research/party/wheel-of-fortune.rules.md

## Core loop
Each round is a hangman puzzle (a phrase on a 4-line letter board, category announced). The player in control **spins the 24-wedge wheel**: most wedges are cash ($500–$900 plus a round top value $2,500/$3,500/$5,000), plus 2 Bankrupt (lose the round's cash and any Wild Card/Million wedge) and 1 Lose A Turn. On a cash wedge the player calls a **consonant**; every occurrence is revealed and they earn wedge value × occurrences; they may then spin again, **buy a vowel** for a flat $250 (any number of occurrences), or **solve** (must recite the puzzle exactly). Control passes on Bankrupt/Lose a Turn, a wrong or repeated letter, a wrong solve, or a timeout. Solving banks the round's cash/prizes (minimum $1,000 per solved round); unsolved rounds' cash is lost. Special wedges: Wild Card (extra consonant or a 4th bonus consonant), Mystery wedges (flip for $10,000 or Bankrupt), Prize Puzzle round, Express wedge ($1,000 per consonant, keep going without spinning; a miss = Bankrupt), Million Dollar Wedge. **Toss-ups** ($1,000/$2,000 and a "triple toss-up") reveal random letters one at a time and the first to buzz in with the exact solution wins cash and control. **Speed-up** final round: one final spin sets a per-consonant value (+$1,000), vowels are free, each player calls a letter then has 3 seconds to solve. Highest total plays the **Bonus Round**: pick 1 of 3 categories, spin the 24-envelope bonus wheel, R S T L N E are revealed, pick 3 more consonants + 1 vowel (+1 consonant with a Wild Card), 10 seconds of unlimited guessing to win the envelope ($40,000–$100,000 or $1,000,000 with the Million wedge).

## Structure (one line each)
- **Turn structure:** sequential (spin/call/buy/solve until control passes); toss-ups and speed-up are real-time buzz/timed
- **Hidden information:** the puzzle text (hidden letters revealed progressively); envelope prize; mystery wedge reverse
- **Components:** letter board (52 spaces: 12/14/14/12 across 4 rows), 24-wedge cash wheel with Bankrupt ×2 and Lose A Turn ×1 and special wedges, 24-envelope bonus wheel, buzzers, puzzle bank (phrase + category), score displays; no cards/dice
- **Player interaction:** control passing, racing to solve, buzz-in toss-ups; Bankrupt swings
- **Elimination:** no
- **Scoring / win:** cash per revealed consonant (wedge × count), $250 per vowel purchase, round winner banks round total; highest cumulative total after the speed-up wins and plays the bonus round for a fixed prize
- **Teams / roles:** none (or fixed teams of 2 in special weeks); host + letter-turner roles
- **Content needs:** puzzle bank — phrases with categories (the show uses ~6–9 puzzles per episode incl. toss-ups); letter frequency matters for difficulty

## Complexity
2 — spin/consonant/vowel/solve is instant; the many special wedges, minimum-round-value, Bankrupt scope and bonus-round letter set need a paragraph each.

## Unusual mechanics
- A **random spinner** (wheel) whose outcome sets per-letter value and can void a round (Bankrupt) or a turn — a weighted random with 24 wedges, not dice.
- Hangman-style letter board with reveal-all-instances, vowel-vs-consonant distinction, and a fixed vowel price.
- Real-time toss-ups (letters auto-reveal on a timer, one buzz per player) and the speed-up round's 3-second solve window.
- Exact-recitation solve adjudication (free text/voice; digital versions usually letter-by-letter entry or fuzzy matching).
- Bonus round fixed free letters (RSTLNE) + player-chosen 3+1, 10-second timer, prize envelope randomization.
