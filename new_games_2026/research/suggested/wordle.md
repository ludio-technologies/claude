# Wordle
- **Also known as:** Wordle (NYT Games); Hasbro's Wordle: The Party Game (2022, official tabletop); descendants/clones: Dordle, Quordle, Octordle, Sedecordle (2/4/8/16 words at once), Absurdle (adversarial), Squabble (battle royale), Nerdle, Heardle, Worldle, Semantle, Sweardle, Lewdle, Taylordle etc.; ancestors: Jotto (1955), Word Mastermind, Bulls and Cows, the Lingo TV format
- **Designer / Publisher / Year:** Josh Wardle (Welsh software engineer) / self-published web game Oct 2021 (prototype 2013 as "Mr. Bugs' Wordy Nugz"); The New York Times Company since Jan 2022 ("low seven-figure sum")
- **Players:** 1 (daily solo); 2–4 for Hasbro's party game; any number for informal race/shared-board play (best at: 1 solo, 4–6 as a party race)
- **Playtime:** 2–5 min per word
- **BGG weight:** n/a (digital; Wordle: The Party Game is BGG 369306, ~1.0)
- **Rules source:** https://www.nytimes.com/games/wordle/index.html (in-game "How to Play"); reference text used: https://en.wikipedia.org/wiki/Wordle — `PUBLIC SUMMARY` (rules are public; the word list and brand are NYT IP — NYT has issued DMCA takedowns against clone repositories and sued Worldle)
- **Saved as:** research/suggested/wordle.rules.md

## Core loop
One secret five-letter word per day, the same for everyone worldwide. The player has **six guesses**; each must be a real five-letter word from the allowed-guess dictionary (about 12,900–14,800 words; an unlisted word is rejected with "Not in word list" and does not consume a guess). After each guess every tile is coloured: **green** = correct letter in the correct position, **yellow** = letter is in the word but in another position, **grey** = letter not in the word (duplicate letters are coloured against the answer's exact letter multiset: a second copy of a letter is grey if the answer has only one). Solve within six rows to win; the game reports the row number (1/6 … 6/6, or X/6) and a shareable spoiler-free emoji grid. **Hard mode**: every revealed green letter must stay in place and every yellow letter must be reused in subsequent guesses. Answers come from a curated list of ~2,300 common words (NYT-edited since Nov 2022; American spelling); stats track games played, win %, current/max streak and a guess-distribution histogram. There is no scoring beyond the row count.

## Structure (one line each)
- **Turn structure:** solo, untimed, sequential guesses; party variants below make it simultaneous or a real-time race
- **Hidden information:** the secret word (system-held; in the party game held by a rotating host)
- **Components:** 6×5 letter grid; on-screen keyboard that inherits tile colours; answer list (~2,309 words) and allowed-guess list (~10,657 additional, ~13,000 total); no dice, cards or board
- **Player interaction:** none in the base game (shared daily word → social comparison via the emoji grid); competitive only in variants
- **Elimination:** no (fail = X/6)
- **Scoring / win:** win = solve in ≤6; "score" = number of rows used (lower is better); streaks
- **Teams / roles:** none (host role in party variants)
- **Content needs:** word list — a curated answer list (~2,300) plus a validity dictionary (~13,000); needs an original list to avoid NYT IP

## Complexity
1 — universally known in 2026; the only rules people get wrong are duplicate-letter colouring and hard mode.

## Unusual mechanics
- **Dictionary validation** and the exact duplicate-letter colouring algorithm (greens first, then yellows consumed left to right against remaining letters).
- **Keyboard state**: the on-screen keyboard accumulates the best-known status of every letter (green > yellow > grey).
- Everything else is standard; the interesting part for a digital party adaptation is the **multiplayer variants people actually play**:
  - **Race / "Wordle with friends"**: everyone gets the same secret word at the same time on private grids; first to solve wins, or fewest guesses wins with time as tie-break (this is how Squabble's Blitz mode and most "Wordle party" apps work — Squabble also runs a battle-royale where a health bar drains per second and correct greens/yellows restore it, last one standing wins).
  - **Host-picks-the-word / Hasbro's Wordle: The Party Game (2–4 players)**: one player is the Host and writes a secret word behind a shield; the others guess on dry-erase boards and the Host marks green/yellow; players score points equal to the row on which they solved (1–6; 7 if unsolved is the common rule — verify in the box) and lowest total after everyone has hosted wins; modes: Classic (untimed), Fast Play (fewer rows), Timed (sand timer per guess), Teams.
  - **Shared board / hot-seat**: one grid, players take turns entering a guess, last correct guesser wins (or the team solves cooperatively before the rows run out).
  - **Multi-word**: Dordle/Quordle/Octordle — one guess feeds 2/4/8 grids at once with 7/9/13 rows.
  - **Absurdle**: adversarial — the answer set shrinks to the largest remaining bucket consistent with the hints, so the "secret word" is chosen against you.
  - **Custom-word links**: "make your own Wordle" sites encode a chosen word in a URL for friends — the digital equivalent of the host-picks variant.
  - Lingo (the 1987 TV format) is the two-team, timed, first-letter-given ancestor with a bingo overlay — see research/suggested/lingo.md.
