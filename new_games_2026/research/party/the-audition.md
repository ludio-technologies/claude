# The Audition
- **Also known as:** — (NOT "Casting Call"; earlier probable-ID was wrong — corrected by Ankit 2026-09-19)
- **Designer / Publisher / Year:** Intro Games (Chris Backe), ~2021; 150-card small box
- **Players:** 3–8 (rotating Director; actors = everyone else)
- **Playtime:** 20–30 min (each player Directs once or twice)
- **BGG weight:** n/a
- **Rules source:** https://www.youtube.com/watch?v=tJOqYwB2Lv4 (publisher walkthrough) — `PUBLIC SUMMARY`. Licensed to Ludio (rulebook in Ankit's inbox, pending).
- **Saved as:** research/party/the-audition.video-transcript.txt

## Core loop
Each round one player is the Director. Every other player (an Actor) draws three cards: a Line card (a famous Shakespeare line), a Character card and a Personality card. Actors memorise their Character and Personality, then those two cards are returned face-down, shuffled with everyone else's, and flipped face-up in the middle as a shared pool. Clockwise from the Director, each Actor performs their Line — voice only, any delivery, no other sounds or gestures — trying to convey their Character and Personality. After each performance the Director picks which Character and which Personality card in the pool that Actor was conveying. Both right: Director and Actor each take one of the matched cards (1 point each). Only one right: that card is flipped face-down and scores nobody. Play until everyone has Directed once or twice; most points wins. Variants: use only Characters or only Personalities (easier); add decoy Character/Personality cards to the pool (harder).

## Structure (one line each)
- **Turn structure:** sequential performances within a round; Director picks after each; Director rotates
- **Hidden information:** each Actor's own Character + Personality (hidden from Director; the *pool* of all of them is public)
- **Components:** 150 cards — Line deck (Shakespeare quotes), Character deck, Personality deck
- **Player interaction:** performance → single-judge deduction; everyone else watches
- **Elimination:** no
- **Scoring / win:** 1 pt per correct card to both Director and Actor; most points at end
- **Teams / roles:** rotating Director
- **Content needs:** line list (~50), character list (~50), personality list (~50) — licensed; Ludio can use its own banks

## Complexity
1 — 30-second teach.

## Unusual mechanics
- The Director's guess is a pick-from-pool (two `createVote`s over the face-up cards, or a `selectCentralWidgetDeck` on a card grid) — clean on Ludio.
- Performance is out-of-band voice on camera; the engine sequences and scores.
- Since the pool is everyone's cards, the deduction gets easier as the round goes (elimination) — matches the game's design.
