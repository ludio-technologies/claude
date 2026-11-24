# Spicy
- **Also known as:** — (Spicy: Kitties expansion adds SPICE IT UP! cards)
- **Designer / Publisher / Year:** Győri Zoltán Gábor / HeidelBÄR Games (2020), IELLO, Portal, 999 Games, Hobby World, others / 2020
- **Players:** 2–6 (best at: 4–5; recommended 3–6)
- **Playtime:** 15–20 minutes
- **BGG weight:** 1.30 / 5
- **Rules source:** https://cdn.1j1ju.com/medias/14/8f/ab-spicy-rulebook.pdf (HeidelBÄR English rulebook, mirrored by 1jour-1jeu) `OFFICIAL PDF`
- **Saved as:** research/social/spicy.rules.pdf

## Core loop
Deal 6 cards each; slide the World's End card into the draw deck at a depth set by player count. Clockwise, either **play a card face-down** on the stack and *declare* a number and spice ("7 wasabi"), or **pass** and draw 1. Declarations must ascend within the current spice: first card 1–3 of any spice; then strictly higher in the same spice; after 10, restart at 1–3. The card need not match the claim. Anyone may **challenge** the top card by naming which trait is a lie — "not wasabi!" or "not 7!". Reveal: only the named trait is checked (wilds show all numbers or all spices, so are always wrong if challenged on their missing trait). Challenger right → takes the whole stack as points; wrong → the played-card owner takes it. Loser draws 2 and starts a new stack. Playing your last card must be announced; if it survives unchallenged (or you win the challenge) you take a Trophy (10 pts) and draw 6 new cards. Game ends when a player takes their 2nd trophy (instant win), the 3rd trophy is taken, or World's End surfaces. Score: 1 per won card + 10 per trophy − 1 per card in hand.

## Structure (one line each)
- **Turn structure:** sequential clockwise; challenge is an out-of-turn interrupt by any player
- **Hidden information:** hidden hand; face-down played cards with public (possibly false) declarations
- **Components:** 100 Spicy cards (3 spices × 1–10 × 3 copies = 90, + 5 wild-number and 5 wild-spice), 3 Trophy cards, 1 World's End card, 6 SPICE IT UP! variant cards
- **Player interaction:** bluffing, challenge (Cheat/BS-style), stack capture
- **Elimination:** no
- **Scoring / win:** points from captured stacks and trophies minus hand; 2 trophies = instant win
- **Teams / roles:** none
- **Content needs:** none

## Complexity
1 — "Cheat" with an ascending ladder and a two-axis lie.

## Unusual mechanics
- Challenge specifies **which attribute** is false; only that attribute is checked, so a card can be half-true
- Wild cards are valid for one axis and automatically false on the other
- Challenger can be *any* player at *any* time, including after a pass — engine needs a global reaction window per card
- Declaring an invalid claim forces a take-back and pass
- Deck contains a game-end marker at a player-count-dependent depth
- Empty-hand "last card" must be verbally announced and survives only if nobody challenges (needs an explicit "no challenge" consensus step)
