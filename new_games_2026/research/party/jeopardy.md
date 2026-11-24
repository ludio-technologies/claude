# Jeopardy! (game show format)
- **Also known as:** Jeopardy! (NBC 1964–75, syndicated 1984–), The All-New Jeopardy! (1978), Celebrity/Pop Culture/Masters spin-offs; home versions by Milton Bradley, Pressman, Parker Brothers, Outset Media; countless classroom "Jeopardy" templates (JeopardyLabs, Factile)
- **Designer / Publisher / Year:** Merv Griffin (with Julann Griffin) / Merv Griffin Productions → Sony Pictures Television / 1964
- **Players:** 3 contestants + host (digital: 2–6 buzz-in players)
- **Playtime:** ~22 min of play per episode; full board ~30–45 min at home
- **BGG weight:** n/a (home versions on BGG; e.g. "Jeopardy!" 1964 MB, weight ~1.2)
- **Rules source:** https://en.wikipedia.org/wiki/Jeopardy! — `PUBLIC SUMMARY` (licensed TV format; no rulebook; see also https://www.jeopardy.com/jbuzz/behind-scenes/5-jeopardy-rules-every-contestant-should-know)
- **Saved as:** research/party/jeopardy.rules.md

## Core loop
Three rounds. **Jeopardy! round:** a board of 6 categories × 5 clues valued $200/$400/$600/$800/$1,000 (originally $100–$500; the values are the "answers" grid). The player in control picks a category and value; the host reads the clue, which is phrased as an answer ("He is the only president to marry in the White House"); players ring in with a lock-out buzzer (only after the host finishes — early buzz locks you out for 0.25 s); the first to buzz must respond **in the form of a question** ("Who is Grover Cleveland?") within 5 seconds. Correct: add the value and keep control (choose next clue). Wrong or no response: subtract the value (scores can go negative) and others may buzz. If nobody gets it, the host reveals it and the last chooser picks again. One **Daily Double** hides behind a clue: only the picker plays it, wagering $5 up to the greater of their score or the top clue value ("true Daily Double" = all-in). **Double Jeopardy!:** new 6×5 board at double values ($400–$2,000), two Daily Doubles, lowest scorer picks first, question-phrasing enforced strictly. **Final Jeopardy!:** a single category is announced; every player with a positive score secretly wagers $0 to their whole score, then all see one clue and write a response within 30 s (think music); correct adds the wager, wrong subtracts. Highest total wins (ties → tiebreaker clue since 2014); champion returns.

## Structure (one line each)
- **Turn structure:** mixed — sequential clue selection by the player in control; real-time buzz-in race per clue; Final Jeopardy simultaneous secret wagers and written answers
- **Hidden information:** Daily Double locations (hidden until picked); Final Jeopardy wagers and answers (secret until reveal); no hidden hands
- **Components:** two 6×5 clue boards (30 clues each), 3 Daily Doubles, 1 Final Jeopardy clue; buzzers; score displays; no cards/dice
- **Player interaction:** buzz-in race, wagering, control passing; scores penalize wrong answers
- **Elimination:** no (negative or zero score at end of Double Jeopardy excludes you from Final Jeopardy)
- **Scoring / win:** dollar values added/subtracted; Daily Double and Final wagers; highest score after Final wins; game ends when Final is resolved (rounds end on board clear or time)
- **Teams / roles:** none; host/judge role
- **Content needs:** trivia — 61 clues per game (2 × 30 + 1) organized into 13 categories with graded difficulty, plus answer adjudication (phrasing, acceptable variants)

## Complexity
2 — buzz, answer as a question, right adds/wrong subtracts; Daily Double and Final wagering rules are short but essential.

## Unusual mechanics
- **Real-time lock-out buzzer** with a "buzz only after the clue is read" gate and a lock-out penalty; latency-sensitive online.
- Answer-in-the-form-of-a-question convention (host-judged; digital versions need a human judge or free-text matching with "what/who is" tolerance).
- Hidden Daily Doubles inside the grid; wager bounds (min $5, max = max(score, top clue value)).
- Simultaneous secret wagers and written answers in Final Jeopardy; negative scores allowed; exclusion at ≤ $0.
- Heavy trivia-content dependency (13 categories × 5 graded clues per game).
