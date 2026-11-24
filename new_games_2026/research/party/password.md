# Password (game show format — one-word-clue)
- **Also known as:** Password (CBS 1961–67, ABC 1971–75), Password Plus (1979–82), Super Password (1984–89), Million Dollar Password (2008–09), Password (NBC 2022–, with Jimmy Fallon); home versions by Milton Bradley (1962–) and Spin Master (2025 "Password Party Game"); descendant of the parlour game "Passwords"; cousin of Taboo/Just One
- **Designer / Publisher / Year:** Bob Stewart / Goodson–Todman (rights: Fremantle) / 1961
- **Players:** 4 (two teams of 2: clue-giver + guesser), scalable to any two teams; host
- **Playtime:** 15–25 min (best-of-3 games plus bonus round)
- **BGG weight:** n/a (home versions on BGG unrated/low; e.g. "Password" 1962 MB)
- **Rules source:** https://en.wikipedia.org/wiki/Password_(American_game_show) — `PUBLIC SUMMARY` (licensed TV format; no rulebook)
- **Saved as:** research/party/password.rules.md

## Core loop
Two teams of two. A secret "password" (a common noun/verb/adjective) is shown to one player on each team (and to the audience). Teams alternate: the clue-giver says **exactly one word** (no part of the password, no hyphenated/multi/made-up words, no gestures; proper nouns allowed, repeats allowed); their partner makes one guess. On a miss the *same* password passes to the other team, whose giver adds a new one-word clue (the guesser has heard all previous clues). The value starts at 10 points (6 in the 2022 version) and drops by 1 per failed attempt; an illegal clue kills the word. The first team to 25 points (15 in 2022) wins the game; matches are best-of-3 with partners swapping between games; 2022 adds one "shoot the moon" (8-point single-clue gamble) per game. **Lightning Round** (bonus): 5 passwords in 60 seconds, one-word clues, $50 each (2022: 10 passwords A→J in 60 s, partner switch at 30 s, $1,000 each, $25,000 for all ten, then a final double-or-nothing password).

## Structure (one line each)
- **Turn structure:** sequential alternation between teams on the same word; lightning round is real-time timed
- **Hidden information:** password hidden from the two guessers only (givers + audience see it)
- **Components:** word list (passwords), score tallies, 60-second timer; no cards/dice in the show (home game: password cards with a red-filter viewer)
- **Player interaction:** constrained communication (one word), alternating-team "auction" of shrinking value on a shared word
- **Elimination:** no
- **Scoring / win:** password worth 10→1 (or 6→1) declining per attempt; first to 25 (15) wins the game; best-of-3; bonus round cash
- **Teams / roles:** fixed teams of 2, roles (giver/guesser) alternate each word or each game
- **Content needs:** word list — a few hundred common words graded for clue-ability (the show used ~10–15 per episode)

## Complexity
1 — "one word clue, one guess, the word passes across, value drops" is the entire game.

## Unusual mechanics
- Strict **single-word** clue with legality adjudication (a judge role: illegal clue forfeits the word); a digital version needs free-text clue entry and either a human judge or simple validation (one token, not containing the password stem).
- Shared word alternating between teams with cumulative public clue history and a declining point value.
- Timed lightning round with pass/skip and partner hand-off (2022).
- Otherwise pure text/voice party game — no cards, board or randomness beyond word draw.
