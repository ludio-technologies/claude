# Making a Quick Rules carousel

A carousel is 4-6 looping 640x520 GIFs that teach one game. The admin popup takes
URLs only, so every explanation is drawn into the frame: picture on top, then a
headline and ONE short grey line.

## Per game

1. Read `cache/dossiers/<slug>.md`: the rulebook (the authority on rules), teams and
   colors, on-screen wording, and every card and image the game uses. Need more? Use
   `show_raw.py <slug> <regex>`, which prints matching game JSON only. NEVER fetch or print a
   whole setup with curl or Python: the API response carries private account fields.
2. Write `<slug>_quick_rules.py` with `from qr_kit import *`, ending in
   `kit_cli("<slug>", SLIDES)`. `hearts_quick_rules.py` is the model: about 85 lines.
   Read `qr_kit.py` and `qr_common.py` once for what's available.
3. `/usr/bin/python3 <file> --overview`, then LOOK at `out/<slug>/overview_<slug>.png`.
   Fix and repeat until clean. Then run it with no flags to render the GIFs.

## What good looks like

- One idea per slide: the goal, a turn, the twist, scoring, how you win. Fewer and
  clearer beats complete. Something happens on every slide, and nothing is ever blank.
- Use the game's real art through `art(url)`: cards, card backs, boards, wallpapers,
  role avatars. Never invent or AI-generate art. If a card's art is only text,
  `word_card()` is fine. Look at any image you use (filenames lie).
- **Every example must be legal and the numbers must add up**, across frames and slides:
  who may play, who wins, what it scores, whose turn is next. Check it against the
  rulebook line by line. If the rulebook is unclear, leave it out and say so.
- Use the game's own names for roles, cards and phases.
- Use names or "they", never he/she/his/her. American spelling (color, favorite, canceled). Keep example words clean.
- Sub-line on one line; never leave one word alone on a second line.
- Nothing covers a word, number or face that matters. Cursors and moving cards are
  drawn last. Pop-ups stay above y=366. Parked cursors are off-canvas (x=-140 or W+60).
- Every GIF under 0.6 MB (fewer moving photos, smaller art, shorter loop).

## Limits

Read-only on Ludio: no writes to any setup, deck or admin page, no opening games or
calls, no `--upload`, no git commits. Don't edit `qr_kit.py`/`qr_common.py` (other
games depend on them); keep one-off helpers in your own script, and report any kit bug.
Use your own scratch folder, never shared filenames. Don't put `{` or `}` next to
quotes in Bash, and don't chain `cd X && ...`: put Python in a file and run it by path.
