# Keeping Quick Rules carousels in step with the games

Every prod game (except the trivia nights, Scorekeeping, Quantum Pitfall and Team Trivia)
has a Quick Rules carousel: 4-6 GIFs at
`https://res.cloudinary.com/liars-club/image/upload/images/quick_rules/<slug>/<slug>_<n>.gif`,
listed in the setup's `quickRules` field. The GIFs are drawn by
`scripts/quick_rules/<slug>_quick_rules.py` from the game's own art, so when a game changes,
its carousel can go stale. This is how to find and fix that.

## 1. Find what is stale

    /usr/bin/python3 scripts/quick_rules/qr_drift.py check            # every carousel
    /usr/bin/python3 scripts/quick_rules/qr_drift.py check pitfall    # one game

It compares prod with `baseline/<slug>.json` (the game as it was when its slides were
last published) and lists, per carousel: RULEBOOK sections, GAME JSON parts, SETUP banner
or description, DECKs, and the images the slides use (ART CHANGED = new bytes at the same
URL, ART GONE = the game no longer uses that URL). Run it after you change a game, or
any time. It is read-only.

A flag means "look", not "broken": a gameLoop change may not touch anything a slide says.

## 2. Fix

| What changed | What to do |
|---|---|
| Card art, banner, wallpaper replaced at the SAME URL | `qr_drift.py forget-art <slug>` (the renderer caches images by URL), then re-render |
| Art moved to a NEW URL (ART GONE) | find the new URL in the game or deck JSON (`show_raw.py <slug> '<name>'`) and replace it in the slide script |
| Cards added, removed or renamed (DECK) | update any slide that shows or names those cards |
| Rules or logic (RULEBOOK / GAME) | `slide_text.py <slug>` prints every line the slides say; check each against the LIVE game JSON with `show_raw.py` (the JSON is the truth, rulebooks drift) and edit the script |

Then: `/usr/bin/python3 scripts/quick_rules/<slug>_quick_rules.py --overview` and LOOK at
`out/<slug>/overview_<slug>.png` (every slide, every frame row) until it is right.
House style and limits are in `GUIDE.md`.

Pitfall's slides also serve Pitfall League and Speedfall (same folder); `check` lists every
setup that uses a carousel.

## 3. Publish

    bash scripts/quick_rules/publish.sh <slug> [<slug> ...]

Renders, uploads to the SAME URLs (signed, `invalidate=true`, so players see the new GIFs
without any prod change), byte-checks every GIF against Cloudinary, and records a fresh
baseline. Needs the Cloudinary key in `~/.config/cloudinary/credentials.json`.

Only if the NUMBER of slides changed does prod need a write: the setup's `quickRules` list
must name exactly the new GIFs. `publish_check.py <slug>` says `quickRules=DIFFERENT` when it
does. That PATCH needs Ankit's logged-in admin page (Chrome extension, or a console script
Ankit pastes; see `make_paste_script.py` for the guarded pattern). Never print a whole setup:
the setup API also returns the creator's account record.

## 4. A new game

Follow `GUIDE.md`; `prep_games.py` writes a dossier for every prod game without a carousel.
After publishing, set `quickRules` on prod, then `qr_drift.py snapshot <slug>` if
`publish.sh` ran before the setup had its `quickRules` (the snapshot finds the game through
them).

## Files

- `<slug>_quick_rules.py` one script per carousel; `qr_kit.py` + `*_kit.py` shared drawing
  pieces (changing them re-draws many games: re-render and review every game that imports them)
- `baseline/` fingerprints, committed; `out/` renders and `cache/` art + dossiers, not committed
- `out/<slug>/assets_used.json` images a render used (written by `qr_kit.art()`)
- `baseline/<slug>.art.txt` hand-kept image list for the five early scripts that predate
  the kit and load art themselves (Pitfall, Piranha). Betterbox and Lucky Letters draw from the
  repo's own card-art folders (`scripts/letterbox/letterbox_art`,
  `scripts/lucky_letters/lucky_letters_art`): re-render them whenever those folders change.
  Nexus draws everything itself.
- `slide_text.py` every text line on a carousel; `show_raw.py` grep a game's live JSON
- `AUDIT_BRIEF.md` / `FIX_BRIEF.md` briefs used for the 2026-11 audit of slides vs live games
