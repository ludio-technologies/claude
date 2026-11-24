# Rules-research output schema

Write ONE markdown file per game at `research/<group>/<slug>.md` (slug = lowercase, hyphens).
Also save the rules source itself next to it when you can: `research/<group>/<slug>.rules.pdf`
(official rulebook PDF, downloaded with curl) or `research/<group>/<slug>.rules.md` (full rules text
pasted from a wiki / BGG rules summary / publisher page). If you cannot find rules anywhere public, say so.

Each `<slug>.md` MUST have exactly these sections, in this order. Be factual and terse. No filler.

```
# <Canonical title>
- **Also known as:** other names / editions (or "—")
- **Designer / Publisher / Year:**
- **Players:** N–M (best at: …)
- **Playtime:** minutes
- **BGG weight:** x.xx / 5 (or "n/a")
- **Rules source:** URL of the official rulebook PDF if one exists; otherwise best public URL.
  Mark one of: `OFFICIAL PDF` | `PUBLIC SUMMARY` | `NOT PUBLIC` (licensed / only in the box)
- **Saved as:** research/<group>/<slug>.rules.pdf | .rules.md | none

## Core loop
3–6 sentences a game designer would write: what a turn is, what a round is, how it ends, how you win.

## Structure (one line each)
- **Turn structure:** simultaneous | sequential | real-time | mixed (say which phases are which)
- **Hidden information:** none | hidden hand | hidden role | hidden objective | secret bids (list all)
- **Components:** deck size + card anatomy (suits/ranks/values/special cards), dice, board/grid (dimensions), tokens, timer
- **Player interaction:** e.g. trick-taking, bidding, voting, bluffing/challenge, trading, direct attack, co-op
- **Elimination:** yes/no
- **Scoring / win:** how points accrue; game-end trigger
- **Teams / roles:** none | fixed teams | hidden teams | rotating roles
- **Content needs:** none | prompt list | word list | trivia questions | images (say how many the base game ships with)

## Complexity
Rules complexity 1–5 (1 = explain in 30 seconds, 5 = needs the rulebook open) and a one-line justification.

## Unusual mechanics
Bullet anything that a generic digital card-game engine might NOT natively support: e.g. physical
dexterity, cards of different sizes, a hex grid, hidden movement on a map, simultaneous real-time
actions, drawing, secret communication, table talk restrictions, a deck that changes between rounds.
If nothing, write "none".
```
