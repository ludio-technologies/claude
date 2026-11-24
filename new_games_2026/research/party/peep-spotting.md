# Peep Spotting
- **Also known as:** — . Publisher identification: **ToToTam Games** (Jason "ToToTam" Tam, Australia; tototam.com.au), not "Toto Games". The PNP file name prefix "ToTo_PNP_EN_PS" = ToToTam / Print-and-Play / English / Peep Spotting. Siblings in the "spotting series": Cat Spotting (2025), Dog Spotting (2026 KS); same designer's Coffee Up! is already on Ludio.
- **Designer / Publisher / Year:** ToToTam (Jason Tam); art from Open Peeps (Pablo Stanley, CC0) / self-published, Kickstarter May 2024 (#MicroGameMay, 459 backers) / 2024; entered the BGG 2024 Two-Player PnP Design Contest
- **Players:** 2 (best at: 2; head-to-head only)
- **Playtime:** 5–15 min
- **BGG weight:** n/a (BGG 417902, 4 ratings)
- **Rules source:** Kickstarter page rules overview https://www.kickstarter.com/projects/tototam/peep-spotting + BGG WIP thread https://boardgamegeek.com/thread/3241734 — `PUBLIC SUMMARY` (the full rules are a single instruction card inside the PNP/box; the PNP demo is free on https://tototam.itch.io/peep-spotting and Ko-fi, general release on tototam.com.au)
- **Saved as:** research/party/peep-spotting.rules.md

## Core loop
A competitive "Where's Waldo". Shuffle the 3 **Crowd Cards** (dense black-and-white crowd illustrations of ~50 people each) and lay two face-up and one face-down. Flip the top **Peep Card** (one character drawn in the Open Peeps style — same body, distinct hair/glasses/clothes). The Peep appears on exactly one of the three crowd cards, possibly the hidden one. Both players scan simultaneously; the first to **slap** a crowd card claims it — if you cannot find the Peep on either visible card, slap the face-down card as a deduction/gamble. The slapper then has 10 seconds to point to the Peep on that card; correct → take the Peep card as 1 point; wrong → the opponent gets it. Re-shuffle/re-deal the crowd cards each round (the designer suggests stacking them vertically so both players are equidistant). Play through the Peep deck (14 in a physical copy; each copy ships a different 14 of ~150); most Peeps wins. Playtest feedback led to the "slap the hidden card" rule being made explicit and to denser crowds; replayability is limited by memorising locations.

## Structure (one line each)
- **Turn structure:** simultaneous real-time (both search at once; first slap wins the attempt)
- **Hidden information:** one crowd card is face-down each round (hidden from both); the Peep deck order
- **Components:** 18 cards — 1 instruction card, 3 Crowd Cards, 14 Peep Cards (from a pool of 150+; PNP backers got all Peeps). **Two card types of different physical size (see below).** No dice/board; a 10-second count (no timer component).
- **Player interaction:** speed race, slap-to-claim, bluff/gamble on the hidden card
- **Elimination:** no
- **Scoring / win:** 1 point per Peep card won (or awarded to the opponent on a failed spot); most Peeps when the deck is exhausted wins
- **Teams / roles:** none
- **Content needs:** images — 150+ Peep portraits and 3 (physical) / more (PNP) crowd illustrations, all derived from the CC0 Open Peeps library; every copy is a unique 14-Peep subset

## Complexity
1 — three sentences.

## Unusual mechanics
- **Two card sizes (confirmed from the PNP layout photo on the Kickstarter page and the designer's notes):** (1) **Peep Cards** — small, poker-size portrait cards (63×88 mm class), one character each, printed 8-up on an A4 PNP sheet; (2) **Crowd Cards** — larger, roughly square cards (~95–100 mm across in the PNP; 3 fronts + 3 "Crowd Card" backs on one fold-and-glue A4 sheet, 2 columns × 3 rows, versus 2 × 4 for Peep cards — so at equal width a crowd card is about a third taller than a peep card), holding the whole crowd. In the hand-assembled Kickstarter physical edition the designer noted (BGG, 2024-03-03) that he had "made everything work on poker sized card" so it fits a poker tuck box; the successor Cat Spotting explicitly moved to "larger tarot-sized" crowd cards by backer request, and the general-release PNP (the ToTo_PNP_EN_PS files) prints crowd cards at the larger size. Measure the actual dimensions from the PNP PDF page layout before building. Digitally: two distinct card templates/aspect ratios — a zoomable large crowd image (players must be able to inspect ~50 tiny figures; 1 hidden face-down) and a small portrait card.
- **Real-time slap race** with a first-touch lock (needs a low-latency "buzz" then a 10-second point-and-confirm step where the slapper indicates a location on the image — i.e. click-on-image coordinate check against the Peep's known position).
- Deduction on the hidden card (slap the face-down card when the Peep is absent from both visible cards) — the engine knows the truth and can auto-adjudicate.
- Per-copy unique subsets (cosmetic; digitally just draw 14 random Peeps).
- Bonus mini-game in the KS edition: a "One Card Maze" Peep Spotting edition (single rotating maze card) — out of scope.
