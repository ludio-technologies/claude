# Push the Button
- **Also known as:** — (The Jackbox Party Pack 6); codename "PushTheButton"; host D.O.D.E. (Digital Officer During Emergencies)
- **Designer / Publisher / Year:** Jackbox Games / Jackbox Games / 2019 (Party Pack 6)
- **Players:** 4–10 (best at: 6–8); no audience participation (official page lists an audience capacity but audience cannot act; support table says no)
- **Playtime:** 15–25 min; hard game clock of 12–20 min depending on player count
- **BGG weight:** n/a
- **Rules source:** https://www.jackboxgames.com/games/push-the-button (official); https://jackboxgames.fandom.com/wiki/Push_the_Button (fullest public write-up incl. tuning table); https://en.wikipedia.org/wiki/The_Jackbox_Party_Pack#Push_the_Button. In-game tutorial only. `PUBLIC SUMMARY`
- **Saved as:** research/drawing/push-the-button.rules.md

## Core loop
A crew on a spaceship; 1–3 players are secretly shapeshifting aliens (aliens know each other). Humans win by ejecting every alien before the ship's clock (12–20 min) runs out; aliens win if time expires with an alien aboard, if a human is ever ejected, or if every player has spent their one button press without finishing the job. The game runs as a series of tests: D.O.D.E. names a Captain (changes each round), who picks a testing room and which crew members take the test (2–4 testees depending on player count). Testees answer on their phones; humans get one prompt while aliens get a subtly different one, so alien answers come out slightly off; all answers are then shown side by side and the crew argues (voice chat is expected). Later in the game aliens receive "hacks" (2 per alien) that swap a chosen player's prompt type for the next test — a hacked human receives the alien prompt (framing them) or a hacked alien receives the human prompt (covering them). At any moment a player may Push the Button (once per player per game): the clock stops, they select suspects to isolate (up to the number of aliens still aboard), and every other crew member votes to eject or not; ejection requires a unanimous yes. Ejecting all aliens wins for humans; ejecting any human loses instantly.

### Testing rooms
- **Writing Pod** — fill-in-the-blank or question; humans and aliens get slightly different prompts (e.g. same sentence, one changed word). Answers displayed as text.
- **Drawing Quarters** — draw a prompt on the phone; aliens get a slightly different subject. Drawings displayed side by side.
- **Opinion Hold** — rate agreement with a statement: Strongly Disagree / Slightly Disagree / Slightly Agree / Strongly Agree; the alien's statement differs slightly (multiple-choice test).
- **Deliberation Deck** — a scenario with three possible decisions; humans see the scenario, aliens see only the three options and must choose blind (multiple-choice test).
- **Bioscanner** — unlocks partway through; 5-minute cooldown; usable alongside other rooms. Two testees see ten glyphs; the Captain sees three of them and describes them aloud; if both testees pick the described glyphs correctly the Captain may scan one player and privately learns whether they are human or alien. Aliens can hack it to feed a testee different glyphs.
- **Probe screen** — always available on the phone: history of every player's answers in every test; for aliens it is also the hacking interface.

### Hacks
- Count = 2 × number of aliens; the on-screen counter shows the total but does not decrease when used, so humans cannot tell how many remain.
- Available from the start if tutorials are off, otherwise after the first few tests. Aliens may hack any player including themselves. A hack applies to that player's next test.

### Extraction
- Button press pauses the timer for discussion. The presser chooses who to isolate; the remaining players vote yes/no; must be unanimous. Failed vote: the isolated players return, the presser's button is spent. If the vote passes and every isolated player is an alien and no alien remains, humans win; if any isolated player is human, aliens win at once. All buttons spent with aliens still aboard = alien win.
- Player-count tuning (wiki): 4p → 1 alien, 2 hacks, 2 testees, 12 min; 5p → 2/4/2/15; 6p → 2/4/3/15; 7p → 2/4/3/18; 8p → 3/6/3/18; 9p → 3/6/4/18; 10p → 3/6/4/20.
- D.O.D.E. makes alien prompts progressively harder to blend as time passes and degrades (the aliens are "deleting" her).

## Structure (one line each)
- **Turn structure:** mixed — Captain selection sequential; tests are simultaneous among testees; discussion real-time; extraction vote simultaneous; global real-time countdown
- **Hidden information:** hidden role (alien/human; aliens know each other), differing prompts, hack usage, Bioscanner results (Captain only)
- **Components:** none physical; prompt banks per room (human/alien pairs), glyph set (10) for Bioscanner, phone canvas, game clock, per-player one-shot button, hack tokens
- **Player interaction:** social deduction, bluffing, accusation, group vote, sabotage (hacks), captain-directed testing
- **Elimination:** yes — ejected players (the game ends immediately if a human is ejected)
- **Scoring / win:** no points; team win — humans win by ejecting all aliens within the time limit, aliens win otherwise
- **Teams / roles:** hidden teams (humans vs aliens), rotating Captain
- **Content needs:** paired prompt lists (human version + alien variant) for writing, drawing, opinion and deliberation tests (game-shipped; count unpublished)

## Complexity
3 — Werewolf-style deduction plus five test types, hack rules and a unanimous-ejection button; the tutorial takes several minutes.

## Unusual mechanics
- Paired prompts: the same test delivers a different prompt to hidden-role players, and the hack mechanic flips which version a player receives.
- Free-hand drawing and free text as deduction evidence (the outputs are compared by humans, never judged by the game).
- Global countdown across the whole game that pauses only during extraction votes.
- One-shot per-player "button" resource; unanimous vote requirement; instant loss on ejecting a human.
- Captain role choosing both the test and the subset of testees (partial participation each round).
- Bioscanner: verbal description mini-game (needs voice) with a private reveal to one player and a cooldown timer.
- Hidden hack budget with a non-decrementing public counter.
