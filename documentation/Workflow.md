# Workflow — from game JSON to staging and production

How a Ludio game gets built, checked and shipped. Engine rules live in `Things to remember.md`; step-by-step
recipes in `recipes/`. Credentials are deliberately not in this repo's docs — ask Ankit.

## The two hosts

| | URL | Use |
|---|---|---|
| production | `https://try.ludio.gg` | live games, real players |
| staging | `https://ptr.ludio.gg` | everything new lands here first |

**The same game has a different setup id on each host** — a prod id 404s on staging. Find an id by listing
`GET /api/setup` and matching on `name` (`type == "DEMO"` rows are demo copies).

**Production is Ankit's call, every time.** Push to staging freely; never push to prod on your own initiative.

## Setups (the game JSON)

- `GET /api/setup/{id}` and `PATCH /api/setup/{id}` are open on both hosts (no auth).
- The game definition lives in **`raw`**. `rules` is the rulebook; `settings` is unused (`[]`).
- To update a game, PATCH `{"raw": <game>}` — a partial PATCH leaves every other field alone. Send `name`,
  `banner`, `description`, `tags`, `rules`, `url` only when changing the Describe metadata.
- **Verify every write** by re-GETting and comparing `raw` to the local file.
- Push with `curl`/Python from the terminal, not by pasting into the admin textarea (it breaks on large payloads).

**Creating a new setup needs the admin panel** — there is no create endpoint. In `/admin/setups` (admin login),
find a similar game and click **Copy**; it appears as `"<name> (1)"` with a fresh id. Snapshot `GET /api/setup`
before clicking and diff after to find the id, then PATCH it with `{name, banner, description, type, raw,
settings: []}`.

## Card decks

- `GET /api/deck` returns the full list; match on `script.name` (`/api/deck/{id}` errors — read from the list).
- `POST /api/deck` with `{"script": {...}}` creates; `PATCH /api/deck/{id}` updates; `DELETE /api/deck/{id}` removes.
- **PATCH an existing deck, never POST it again.** POST makes a second row with the same `script.name`, the engine
  picks one of them (usually the oldest), and the new version is silently ignored. DELETE any accidental duplicate.
- Deck stores are **per host**, even when a deck carries the same id on both. Verify by reading back on the other host.
- The cards JSON lives at `game_jsons/<game>_cards.json` and is exactly the deck's `script`. Adding a set to a
  shared deck is safe and additive.

## Validate before every push

```bash
python3 documentation/validate_game_json.py game_jsons/<game>.json            # game
python3 documentation/validate_game_json.py game_jsons/<game>_cards.json      # cards
python3 documentation/validate_game_json.py game_jsons/<game>_describe.json   # Describe (auto-detected)
```

- **Compare against the untouched production copy, not against zero.** Many live games carry known errors and
  warnings. Same counts after your change = no regression; more = you broke something. For new games, every
  validator error is blocking.
- **Don't `tail` the output** — the error summary prints above the warnings.
- The validator pairs `<game>.json` with `<game>_cards.json` by filename and errors if a `createDeck.name`
  differs from that file's `script.name` (usually it means you wanted `createCustomDeck`). Don't relax that check.
- Where the validator disagrees with production (e.g. a tag prod already uses), production wins: fix the validator.

## Generated games

Most 2026 games are built by a generator in `scripts/<game>/`. **Never hand-edit those files in `game_jsons/`**
— edit the generator and rebuild. Generators end with `review_apply(...)` from `scripts/review_patterns.py`, which
applies the conventions in `Things to remember.md` §9 (play-again cadence, sound gaps, bots, layouts,
American spelling). `LUDIO_NO_SOUND_GAPS=1` rebuilds without the sound pass, to diff a build against what is live.

## Promoting to production (Ankit's call)

**First promotion:**
1. Add the tags (including `"new"`) on staging first, so the copy carries them.
2. **Decks first:** `/admin/decks` → the row's **prod** button. It copies the deck to production with the same
   id, often with no visible toast — verify with `GET try.ludio.gg/api/deck` (script == local) rather than clicking twice.
3. **Then the setup:** `/admin/setups` → the row's **prod** button (`POST /api/setup/{stagingId}/copy-to-prod`).
   It creates a NEW production setup with a new id. The toast can lag several seconds — check production by name
   before ever clicking again.
4. Verify both by read-back on `try.ludio.gg`.

**Every later update to a live game: no prod buttons** — they would create a duplicate game. Instead:
1. Back up the production row.
2. Check production hasn't drifted from what you built on (diff prod `raw` against your base). Patch only if every
   difference is the approved change.
3. Push the deck first if the game needs new deck content: `PATCH try.ludio.gg/api/deck/{id}` with `{"script": ...}`.
4. `PATCH try.ludio.gg/api/setup/{prodId}` with `{"raw": ...}`; edit `rules` surgically if the rulebook changes.
5. Verify each write by GET and compare.

## The Describe JSON (storefront card + rulebook)

Keep it as `game_jsons/<game>_describe.json`, same shape as the admin **Describe** popup:

```json
{ "name": "<Game>", "demo": false, "parallel": false,
  "url": "../setups/ludio-v1-engine-setup/dist_cards/app.output.js",
  "banner": "https://res.cloudinary.com/liars-club/image/upload/images/<game>/banner.png",
  "description": { "summary": "…", "description_title": "<Game> Overview",
                   "# Players": "3-8", "players": "3-8", "Duration": "6 mins/round" },
  "rules": [ { "name": "Basic Rules", "icon": "icon.png", "content": [ { "title": "…", "text": "…" } ] } ],
  "tags": [ "card game", "strategic" ] }
```

- **`url` = the engine bundle.** Anything using `createCard`/`createCustomDeck`/`createGenericCardWidget`/`dealDeck`
  (hybrids included) → `dist_cards/app.output.js`; everything else → `dist/app.output.js`. Never blank.
- **`description`:** all five keys. `description_title` is literally `"<Game> Overview"`. `# Players` and
  `players` are the same string (`"3-12"`, `"2"`, `"1+"`). `Duration` is one value, never a range;
  round-based games use `"N mins/round"`, matching `gameInitOptions.timePerRound`. `summary` is 1–2 sentences,
  about 130 characters.
- **`rules[].name`** only from `Basic Rules`, `Advanced Rules`, `Win Conditions`, `Mechanics`, `Day Voting` — any
  other name silently breaks the rulebook. Include a Win Conditions section. Every `icon` is the string `"icon.png"`.
- **No `<b>`/`<i>`** anywhere in it (shown literally); `<br>` works.
- **Tags:** 2–4, taken ONLY from tags already used on production (re-derive from `GET try.ludio.gg/api/setup`).
  As of Sept 2026: card game, strategic, played in teams, social deduction, word game, icebreaker, creativity,
  collaborative, push your luck, player elimination, trivia, drawing game, set collection, two player, card
  shedding, puzzle, role play, memory, chance, nsfw. Never "filler". Meta-tags that don't count toward the 2–4:
  `licensed` (third-party licensed games — keep it on every copy) and `new` (at launch).
- **Banner:** square (1080×1080), a Cloudinary URL with no `/v<digits>/` segment, its own art per game.

## Art and audio (Cloudinary)

All game art and audio live in the `liars-club` Cloudinary account. Uploads go through the signed API — the
console's upload widget can't be automated.

**Credentials never go in the repo.** Every uploader reads them through an inline `_cloudinary_creds()`:
`$CLOUDINARY_API_KEY` / `$CLOUDINARY_API_SECRET`, else `~/.config/cloudinary/credentials.json`
(`{"api_key": "…", "api_secret": "…"}`, `chmod 600`). Ask Ankit for the values. A new script copies that loader
rather than pasting a key.

- **Folders:** `images/<game>/` and `audio/<game>/` (snake_case). Audio uses the `video` resource type:
  `https://res.cloudinary.com/liars-club/video/upload/audio/<game>/<name>.mp3`.
- **Use version-less URLs** in game JSON and Describe (strip `/v\d+/`), so a replacement upload is picked up.
- **Always sign `invalidate=true` (and `overwrite=true`) on upload**, or the CDN keeps serving the old copy of the
  version-less URL for up to 30 days. Signed params join alphabetically:
  `folder=…&invalidate=true&overwrite=true&public_id=…&timestamp=…<secret>`. Reuse an existing uploader
  (`scripts/carte_royal_mafia/upload_crm.py`, `trivia/cloudinary_upload.py`) rather than writing a new one.
- **Re-uploading identical bytes does nothing** (Cloudinary de-duplicates), so an already-stale asset stays stale.
  Change the bytes (e.g. an invisible PNG text chunk) and upload with invalidate.
- **Verifying:** `?cb=` query strings don't bust this CDN. Check the versioned `secure_url` from the upload
  response, or a transformation prefix (`/f_png/<path>`), and look at the image — a wrong image still returns 200.
- **Art is shared between hosts:** overwriting a public_id changes the PRODUCTION game too, with no JSON edit. Say
  so before doing it to a live game.
- **Transforms:** `e_negate` is its own URL component and comes after the resize. Low-res sources upscale with
  `w_N,c_scale,e_sharpen:60`. Light board tint for widget prompts: `e_colorize:90,co_rgb:<hex>`.

**Finding art:**
- Don't AI-generate imagery; find it.
- Wallpaper = broad and calm (farm, ocean, forest).
- Banner = game-specific (a goat for a goat game; Freepik cute/minimal vectors suit the house style).
- Card art built around real open-source pictures (Fluent Emoji 3D, MIT; Noto Animated Emoji for Lotties) beats
  Pillow geometry.
- Public-domain art: the Wikimedia Commons API (`generator=search&gsrnamespace=6&prop=imageinfo`), keeping only
  "public domain"/"cc0" licences. Re-host on Cloudinary; never hotlink.
- **Always look at what you downloaded** — build a contact sheet. Filenames and searches lie.

**Sound effects:**
- Source: Freesound, filtered to mp3, sorted shortest first; 3–5 s clips that say what happened (truck drive-by,
  punch, explosion).
- The preview mp3 URL on the sound's page downloads with plain `curl`.
- **Normalize before upload:** trim lead-in silence, then
  `ffmpeg -i in -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 44100 -ac 2 -codec:a libmp3lame -b:a 128k out.mp3`
  (punchy events can go to -14 LUFS).
- Short, pithy public_ids (`cheer`, `buzzer`).
- Record each new sound's length in `scripts/sound_lengths.json`, or the sound-gap pass reports it as UNKNOWN.

**Animations:** see `recipes/lottie-animations.md`.

## Play-testing and debugging

- **Ankit play-tests.** Push to staging, validate, and hand off; don't run live calls with bots yourself.
- To try a game by hand on staging: `ptr.ludio.gg` → New call → Create → Start → add bots → search the game →
  Start Game. Runtime errors appear as a red message at the bottom of the screen; debug from the message plus where
  in the gameLoop it fired.
- **A silent freeze (no red error):** bisect with a debug build on STAGING only. Insert a 1–2 s `isAnnounceOnly`
  notification `DBG <group> #<i> before <key>` (with key cache values in the text) before every action in the
  suspect groups, and have the tester report the last one they saw. If it stops before an `emptyAction`, split
  that action's `saveValueInCache` into one action per entry with a `DBG ok` after each.
- Engine documentation: the Ludio Documentation Google Doc (export as text with `/export?format=txt`) and its
  sub-docs; the selector docs read best at `/mobilebasic`. PDFs of the main sections are in `documentation/`.
