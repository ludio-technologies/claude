# "Bigger or Smaller" (Fermi-quantity comparison web game)
- **Also known as:** NOT IDENTIFIED as a specific site under this name. The described format (two Fermi-style quantities, e.g. "mailboxes in the UK" vs "beers drunk per year in Iceland", pick the larger) is the "Fermi comparison" variant of Higher-or-Lower. Closest live sites found: **The Higher Lower Game** (higherlowergame.com — Google search volumes, the original 2016 viral format), **More or Less** (moreorless.io — "which country is bigger / who has more money / which item is heavier" modes), **Higher or Lower Game** (higherorlowergame.com — 150+ category modes incl. country size, prices), **Fermi** estimation games (fermi.gg daily 3-question; fermigg.com solo + live 2-player; fermiquestions.org Wordle-style; playdaily.org/fermi streak-until-10×-off). None matched the exact mailboxes/Iceland pair.
- **Designer / Publisher / Year:** unknown for the exact site; format lineage: Higher Lower Game (Code Computerlove, 2016), Fermi-comparison questions popularized by Chalkdust/"Fermi Poker"/pub-quiz "Which is bigger?" rounds
- **Players:** 1 (solo streak) in every found implementation; trivially 2+ as simultaneous pick
- **Playtime:** 1–5 min per streak; a 10-question round ≈ 3 min
- **BGG weight:** n/a
- **Rules source:** no publisher rulebook — `NOT PUBLIC` in the sense that no canonical site/rules were found; format is folk/public. Reference URLs: https://www.higherlowergame.com/ ; https://moreorless.io/games ; https://www.higherorlowergame.com/ ; https://fermi.gg/ ; https://fermigg.com/
- **Saved as:** none

## Core loop
The screen shows a **left quantity with its value revealed** ("Number of post boxes in the UK — 115,000") and a **right quantity with its value hidden** ("Litres of beer drunk in Iceland per year"). The player picks **Bigger** or **Smaller** (higher/lower). The right value animates up to reveal the truth; correct → +1 streak and the right item slides left to become the new known anchor, a fresh hidden item appears on the right; wrong → game over, show final streak and high score (share button). Some variants show both values hidden and ask "which is bigger?" (a pure A/B pick, no chaining), or score by closeness of a numeric estimate (Fermi games: one guess per question, scored by the ratio guess/answer, streak ends when > 10× off). Multiplayer versions (fermigg.com 2-player) give both players the same questions simultaneously and compare error multipliers.

## Structure (one line each)
- **Turn structure:** simultaneous (everyone answers the same pair) or solo real-time; optional per-question timer
- **Hidden information:** the hidden value of the right-hand item (from all players equally); nothing per-player
- **Components:** a fact database — items with (label, numeric value, unit, source, optional image); no cards/dice/board; streak counter; timer optional
- **Player interaction:** none in solo; in party mode, simultaneous voting/prediction, optionally with per-player streaks or points, or "who's closest" for the numeric-estimate variant
- **Elimination:** yes in streak mode (one wrong answer ends your run); no in points mode
- **Scoring / win:** streak length (solo) or points per correct pick over N rounds; Fermi variants score log-ratio error (lower is better)
- **Teams / roles:** none
- **Content needs:** a curated list of comparable quantities (hundreds+); the game is 100% content — pairs must be same-unit (counts, per-year rates) and sourced

## Complexity
1 — one binary choice per screen.

## Unusual mechanics
- Pure content/quiz engine: needs a numeric facts table, random pairing of same-dimension quantities, and an animated number reveal; no cards.
- Chained anchor mechanic (the revealed item becomes the next comparison base) — a sliding two-slot layout.
- Streak-elimination scoring vs. round-based points are both trivial to model; simultaneous voting (every player picks before reveal) maps directly onto a createVote-style prompt with an image per side.
- Optional Fermi mode needs numeric free-text input and a log-scale closeness score.
