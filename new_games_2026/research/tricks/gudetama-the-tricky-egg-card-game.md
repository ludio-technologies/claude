# Gudetama: The Tricky Egg Card Game
- **Also known as:** Gudetama card game; Holiday Edition (2021 reskin, same rules); a licensed re-theme of the Scandinavian folk game Cucumber / Agurk
- **Designer / Publisher / Year:** Ben Eisner, Steve Ellis / Renegade Game Studios (Oni Press label, Sanrio licence) / 2020
- **Players:** 2–7 (best at: 4–5)
- **Playtime:** 20 min
- **BGG weight:** 1.22 / 5 (BGG id 309862)
- **Rules source:** No rulebook PDF online (Renegade product page now 404; its archived page https://web.archive.org/web/20220119111738/https://renegadegamestudios.com/gudetama/ lists components only). Rules taken from Board Again Games how-to-play https://www.youtube.com/watch?v=P_c82mFKlTU and Game Like A Mother https://www.youtube.com/watch?v=rF0dwc2qICk — `PUBLIC SUMMARY`
- **Saved as:** research/tricks/gudetama-the-tricky-egg-card-game.rules.md

## Core loop
Cucumber with an egg. Deal 7 cards each from a 63-card deck numbered 1–14 (each card's dots show how many copies exist); the rest sit out this round. The leader plays any card; each following player must either play a card equal to or higher than the current highest card in the trick, or else play their LOWEST card. Highest card wins (ties: the later-played card), and the winner leads the next trick — except a 14 forces its winner to nominate someone else to lead. Nothing about the first six tricks scores; only the seventh matters: the winner of the final trick scores its winning card's value as penalty points, kept face-up in front of them. If any 1 is played to the last trick, every player instead scores their own final card. Reshuffle (scored cards stay out) and deal again; when someone reaches 21+ points the lowest total wins (ties: extra rounds).

## Structure (one line each)
- **Turn structure:** sequential
- **Hidden information:** hidden hand; scored cards public
- **Components:** 63 cards valued 1–14, no suits; copy count printed as dots on each card; rules sheet
- **Player interaction:** trick-taking (no suits) — dumping low cards early to avoid being stuck high on the last trick
- **Elimination:** no (tie-break variant eliminates one player per extra round)
- **Scoring / win:** penalty points = value of the winning card on trick 7 only (everyone's card if a 1 appears); game ends when anyone hits 21; lowest wins
- **Teams / roles:** none
- **Content needs:** none

## Complexity
1 — "match-or-beat, otherwise dump your lowest; only the last trick scores." The 14 and 1 exceptions are the whole rulebook.

## Unusual mechanics
- No suits and no follow rule; legal play is "≥ current high card or your lowest card" (engine needs a per-turn min-card check).
- Only the final trick of each hand scores; the 14 lets the winner choose the next leader.
