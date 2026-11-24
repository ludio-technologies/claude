# Quick Rules slide fixes (2026-11-25)

An audit compared each carousel's slides with the LIVE game JSON. The problems for your
games are in `scripts/quick_rules/cache/audit_findings.md` (search for each slug). Fix the
slides so they match what the live game does. Ankit approved fixing all of them.

Read `scripts/quick_rules/GUIDE.md` first: house style and limits all still apply.

## Per game
1. Read the finding(s) for the slug. Re-confirm the exact behavior with
   `/usr/bin/python3 scripts/quick_rules/show_raw.py <slug> '<regex>'` before you rewrite a line
   (numbers, who acts, ties, player-count cases). Never fetch a whole setup.
2. Edit ONLY `scripts/quick_rules/<slug>_quick_rules.py`. Change the fewest slides you can;
   keep the art, layout and slide count unless the fix needs a different picture.
   Every example must still be legal and its numbers must add up across frames.
   When a rule depends on a mode or player count, describe the default or the case shown,
   and say so in a few words (e.g. "with 4 players", "in the default Medium game").
3. `/usr/bin/python3 scripts/quick_rules/<slug>_quick_rules.py --overview`, LOOK at
   `out/<slug>/overview_<slug>.png`, repeat until right. Then run it with no flags to render
   the GIFs (check each GIF is under 0.6 MB). Do NOT pass --upload.
4. Do not edit qr_kit.py, qr_common.py or the shared *_kit.py helpers; if one of them must
   change, say so in your report instead.

Decided by Ankit: Knockout pays +2 per knockout (intended). Spicy Peppers is fine.

## Report (final message only)
Per slug: one line saying what you changed, which slide numbers changed, and the evidence
you re-checked. Flag anything you could not fix or are unsure of.
