# Regicide
- **Also known as:** Regicide (Red/Teal/Legacy editions); playable with a standard 52-card deck + 2 jokers
- **Designer / Publisher / Year:** Paul Abrahams, Luke Badger, Andy Richdale / Badgers From Mars, 2020
- **Players:** 1–4 (best at: 3–4)
- **Playtime:** 10–30 minutes
- **BGG weight:** 1.96 / 5
- **Rules source:** https://badgersfrommars.com/assets/RegicideRulesA4.pdf — `OFFICIAL PDF` (rules released free; the game is playable with a standard deck)
- **Saved as:** research/cards/regicide.rules.pdf

## Core loop
Cooperative. Build the Castle deck: 4 shuffled Kings at the bottom, 4 Queens, 4 Jacks on top; flip the top Jack as the current enemy (Jack attack 10 / health 20, Queen 15/30, King 20/40). Number cards 2–10, the 4 Aces (Animal Companions) and 0–2 Jesters (by player count) form the Tavern draw deck; deal hands to the max size (1p:8, 2p:7, 3p:6, 4p:5). A turn: (1) play one card, or a combo of same-rank cards totalling ≤10, or an Ace paired with one other card, or yield; (2) resolve suit power at the attack value — Hearts: shuffle discard and put that many cards under the Tavern deck; Diamonds: players draw that many cards round-robin up to hand max; Clubs: damage doubles; Spades: permanently reduce this enemy's attack by that much; (3) deal damage; if total ≥ health the enemy is discarded (if damage exactly equals health it goes face-down on top of the Tavern deck as a drawable ally card worth 10/15/20), the next enemy flips and the same player starts a fresh turn; (4) otherwise suffer the enemy's (reduced) attack by discarding cards totalling at least that value — Aces count 1, Jesters 0 — and if you cannot, everyone loses. Enemies are immune to the suit power of their own suit; the Jester (attack 0, played alone) cancels that immunity, skips steps 3–4, and lets its player choose who goes next. No one may yield if every other player yielded on their last turn. Win by defeating the last King.

## Structure (one line each)
- **Turn structure:** sequential clockwise (Jester lets the player pick the next player); all resolution deterministic
- **Hidden information:** hidden hand with strict no-hand-information table talk rule
- **Components:** 52-card deck + 2 Jesters (jokers); 12 royals form a 3-tier enemy deck; Aces = Animal Companions (value 1, pairable); a defeated enemy can re-enter as a player card worth 10/15/20
- **Player interaction:** full co-op, sequencing of suit powers, restricted communication
- **Elimination:** no (single player failing to pay damage = whole team loses)
- **Scoring / win:** no points; win when the 12th royal is defeated, lose when a player cannot discard enough to absorb an attack or cannot play/yield
- **Teams / roles:** none (all one team)
- **Content needs:** none

## Complexity
3 / 5 — four suit powers, enemy immunity, exact-damage capture, combo limits, yield limit and the Jester turn-order twist; each rule is short but there are a dozen of them.

## Unusual mechanics
- Communication restriction: players may not reveal or hint at hand contents (relaxed only after a Jester is played) — a digital version enforces this automatically but should not surface hands.
- Cumulative per-enemy state (Spades shield total, damage so far) that resets when the enemy dies.
- Exact-damage kill moves the royal to the top of the draw deck as a super-card.
- Same player takes a second consecutive turn after a kill; Jester grants a free choice of next player.
- Solo mode flips Jesters as a hand-refresh instead of playing them; Bronze/Silver/Gold victory tiers.
- Diamonds draw is distributed round-robin across players and capped by hand size.
