# Lingo
- **Also known as:** Lingo (US 1987 syndication, Ralph Andrews; GSN 2002–07 Chuck Woolery; GSN 2011 Bill Engvall; CBS 2023– RuPaul); Lingo (Dutch, 1989–2014 and 2019–, the longest-running version); Lingo (UK ITV 2021–, Adil Ray); versions in Canada, Germany, Sweden, Poland etc.; home editions: Lingo board game (Ravensburger/Goliath, NL), "Lingo" mobile apps
- **Designer / Publisher / Year:** Ralph Andrews (format creator) / Ralph Andrews Productions & Bernstein-Hovis; 1987 (US); franchise now owned by All3Media/Objective Media
- **Players:** 2 teams of 2 (TV); 2–8 as a home/party game (best at: 2 teams of 2–3)
- **Playtime:** 22-minute TV episode ≈ 2 rounds + bonus; a home round with a Lingo card takes ~10 min
- **BGG weight:** n/a (TV format; the Dutch board game is BGG 11224, ~1.1)
- **Rules source:** https://en.wikipedia.org/wiki/Lingo_(American_game_show) (format description of all four US versions) and https://en.wikipedia.org/wiki/Lingo_(Dutch_game_show) — `PUBLIC SUMMARY` (no official rulebook; licensed TV format)
- **Saved as:** research/suggested/lingo.rules.md

## Core loop
Two teams alternate control of a **five-letter mystery word** whose **first letter is shown**. The team in control has **five guesses** (rows); each guess must be a valid five-letter word beginning with the given letter, spoken within a time limit (5 s in the 1987/GSN versions, 8 s Dutch, 10 s CBS 2023). After every guess the board marks each letter: **red square** (green from 2011) = right letter, right place; **yellow circle** = in the word, wrong place; unmarked = not in the word. Correctly placed letters stay revealed for the next row. Control passes to the other team — and one extra letter of the word is revealed to them — when a team runs out of time, gives an invalid word (misspelled, proper noun, contraction, hyphenate, wrong length) or misses the fifth guess; if the second team also fails, the word is thrown out. Solving a word scores (25 points GSN round 1, 50 in round 2; $100/$200/$500 by round on GSN 2011) **and earns two draws from the team's ball hopper** for the **Lingo card**: a 5×5 bingo card of numbers (one team odd, the other even) with 7 (1987) / 10 (GSN 2002) / 9 (GSN 2011) squares pre-covered. Numbered balls cover matching squares; a **red ball** ends the draw; a **prize/stopper (gold, "?") ball** is kept for a bonus or covers any square. Completing five in a row/column/diagonal is a **LINGO** (+50 pts on GSN; $500/$1,000 in 1987) and the team gets a fresh card. After the timed rounds, the higher-scoring team plays **Bonus Lingo**: as many five-letter words as possible in 2 minutes with 2 letters pre-revealed (first + one more), then draws balls against a Lingo card for a jackpot. The 2023 CBS revival drops the bingo entirely: Golden Guess (first-row solve) pays $5,000 and each later row pays less ($2,500/2,000/1,500/1,000), with "Super Lingo" 10–12-letter words and a two-minute "Lingo Showdown" final.

## Structure (one line each)
- **Turn structure:** sequential alternating team control within a word; each guess is a real-time timed response; ball draws are a luck phase after each solved word
- **Hidden information:** the secret word (known only to the host/system); ball hopper contents random
- **Components:** word list of common 5-letter (and 6/7/8-letter in Dutch/CBS) words; 5×5 guess grid per word; two 5×5 Lingo bingo cards (odd / even numbers 1–75-style); ball hopper per team: numbered balls + 3 red balls + gold/prize/"?" balls; countdown timer per guess
- **Player interaction:** turn-passing on failure (your mistake hands the opponents the word plus a free letter); otherwise parallel racing
- **Elimination:** no
- **Scoring / win:** points/money per solved word (scaled by round) + Lingo bonuses; highest total after the fixed rounds wins and plays the bonus round; tie-break on GSN was a 7-letter word on the buzzer
- **Teams / roles:** fixed teams of 2 (TV); host adjudicates validity
- **Content needs:** word list (validity dictionary + curated answer list; the modern Wordle lists of ~2,300 answers / ~13,000 valid guesses are the obvious stand-in)

## Complexity
2 — the word-guessing half is Wordle-familiar in 2026; the Lingo bingo card, ball types and control-passing rule add a couple of minutes.

## Unusual mechanics
- **Real-time timed verbal guesses** (5–10 s per guess) with **validity adjudication** — needs a dictionary check and a per-row clock.
- **Control passing with a free letter**: an invalid/failed guess transfers the same partially-revealed word to the opposing team and reveals one more letter — asymmetric continuation of one grid by two teams.
- **Bingo overlay**: a 5×5 number card per team with a random ball-draw phase (numbered / red stop / gold prize / "?" wildcard balls) — a luck mini-game bolted onto the word game; a digital version needs an RNG hopper widget.
- **Wordle relationship**: Wordle (2021) is essentially single-player Lingo without the first letter, the timer, the teams or the bingo — six guesses instead of five, green/yellow/grey instead of red/yellow. Wikipedia and the press describe Wordle as "conceptually and stylistically similar to Jotto and Lingo"; the CBS 2023 Lingo revival was commissioned explicitly "hot off the Wordle craze". So a Lingo adaptation can reuse a Wordle engine and add: given first letter, 5 rows, per-guess timer, team hand-off with extra letter, and the optional bingo card.
- Bonus round variants (No Lingo — *avoid* completing a line; Bonus Lingo — 2-minute word blitz then ball draw for jackpot) are separate solo modes.
