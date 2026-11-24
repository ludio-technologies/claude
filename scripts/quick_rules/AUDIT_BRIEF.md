# Quick Rules audit brief (read-only)

Each Ludio game on prod has a Quick Rules carousel: 5-6 GIF slides with text baked in.
Many slides were written from the game's RULEBOOK, which is often out of date. The truth is
the LIVE GAME JSON (what the engine actually runs). Your job: for each game you are given,
find every slide claim that the live game JSON contradicts, or that it does not support.

## Tools (run with /usr/bin/python3, absolute paths, no `cd X && ...`)
- `scripts/quick_rules/slide_text.py <slug> ...` prints all text baked into that game's slides
  (names like Sam/Priya are sample players; ignore code comments that slip through).
- `scripts/quick_rules/show_raw.py <slug> '<regex>' [context]` greps the LIVE game JSON (the
  `raw` field only). Use it as often as you need.
- `scripts/quick_rules/cache/dossiers/<slug>.md` is a summary made earlier tonight (rulebook,
  teams, on-screen text). The rulebook in it may be stale; the JSON is the authority. Note: 48
  rulebooks were corrected tonight, so the dossier rulebook may be older than prod's.
- `scripts/quick_rules/<slug>_quick_rules.py` is the slide script, if you need context.
- Repo copies of game JSONs (`game_jsons/`, `new_games_2026/`) may be stale; prefer show_raw.

## Hard rules
- READ-ONLY. Do not edit any file, do not upload, do not call any API except the GETs that
  show_raw.py makes. Never write to prod or Cloudinary.
- SECURITY: never fetch or print a whole setup from try.ludio.gg/api/setup; the API leaks the
  creator's account record. Only use show_raw.py.
- Bash hook: no `{` or `}` next to quotes, no heredocs. Write helper scripts to the scratchpad
  dir given to you and run them by path if you need loops.

## What to check (per game)
Numbers (cards dealt, rounds, timers, points, targets, player-count rules), turn order and who
chooses what, how scoring works, win and end conditions, team names/colors, card names, what is
allowed or forced. Skip pure flavor and sample-player choices (e.g. "Sam plays a 9").
If a slide claim depends on player count or an option, say which case the slide shows.

## Report (your final message, nothing else)
A JSON list, one object per problem:
`{"slug": "...", "slide_text": "exact text from slide_text.py", "problem": "what the live game does instead",
  "evidence": "short quote of the JSON, with the gameLoop step name", "confidence": "high|medium"}`
Then one line per game you found clean: `CLEAN <slug>`.
Report only things you verified in the live JSON; do not report rulebook-vs-slide differences
alone. Be brief; no prose beyond the list.
