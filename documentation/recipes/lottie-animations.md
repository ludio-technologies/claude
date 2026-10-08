# Lottie animations

## How the game uses them

Animations are Lottie JSON URLs in `gameInitOptions.animations`, keyed by an alias, and played on a player's camera with `animateBox`:

```json
{"key": "animateBox",
 "payload": {"cached": {"animation": "<alias>"},
             "computed": {"userIds": {"selector": "createList", ...}}}}
```

`animation` takes the alias **string**, so a per-rank animation is just aliases `"1"`, `"2"`, … plus `toString(rank)` at play time — the shape Climb the Ladder (15 aliases) and Emperor (13) both use.

**Always fetch and validate a Lottie URL before shipping it** — a dead one renders nothing and reports nothing. Check the body parses as JSON and has `layers` plus `v`/`fr`, not merely HTTP 200.

## Sourcing shortcut: no workspace click-path (2026-09-30, Switcheroo)

This is much cheaper than the click-path below. It took about 6 browser calls for 6 animations.

1. **Harvest.** Open any lottiefiles.com page. Define a JS `harvest(kw)` that same-origin `fetch`es
   `/free-animations/<kw>`, regexes the `/free-animation/<slug>` links, then fetches each detail page.
   Slugs carry MIXED-CASE ids now (`hot-air-balloon-PeJSIACH30`), so match `[A-Za-z0-9-]+`; a lowercase-only regex finds zero (2026-10-01).
   Each detail page carries its preview `https://assets-v2.lottiefiles.com/a/<uuid>/<id>.lottie`.
   Loop keywords in a fire-and-forget async block; awaiting 20 keywords inline times out CDP after 45 s.
2. **Look.** `await import('https://cdn.jsdelivr.net/npm/@lottiefiles/dotlottie-wc@latest/+esm')`, then replace
   `document.body` with a numbered grid of `<dotlottie-wc src=… autoplay loop>` tiles and screenshot it to pick.
3. **Convert and host.** Download the `.lottie` with a curl User-Agent (urllib's default gets a 403). It is a zip:
   take the animation JSON (v1 zips: `animations/<uuid>.json`; v2 zips: `a/Main Scene.json`, so match any
   `.json` except `manifest.json`), inline any `images/` as data URIs, and upload it as a Cloudinary **raw** file
   (`animations/<game>/<alias>.json`, `invalidate=true`). The Not My Problem precedent does the same.
   Check the hash and that the JSON has `layers`/`fr`. Script: Switcheroo's `scripts/switcheroo/assets.md` records the picks.

Freesound has a similar shortcut. Same-origin `fetch('/search/?q=…&f=type:mp3&s=Downloads+(most+first)')`,
parse it with DOMParser, and read `.bw-search__result` for the `[aria-label]` title, `data-score`, `data-duration`
and `data-mp3`. Space queries about 2.5 s apart, or the results come back empty.

## Sourcing: browser only

lottiefiles.com returns **HTTP 403 to WebFetch**, so it cannot be scraped. Ankit has a Team Plan account under "Ankit's Workspace" (email `ankit@ludio.gg`) — premium tiles work because of it. He is normally already logged in; if not, stop and ask, since you cannot enter his password.

**Working click-path (Sept 2026 UI):**

1. `https://lottiefiles.com/free-animations/<keyword>` goes straight to results. Search a **simple singular** keyword — `brain`, not `brains`; their search doesn't lump singular/plural.
2. **Prefer FREE tiles** (no crown badge). Premium/IconScout tiles open a different popup with no asset-CDN path.
3. Click tile → **Asset & Embed** tab → **Save to workspace**. That navigates to `app.lottiefiles.com` and opens Download & Handoff on the CDN tab. (An animation saved in a previous session shows **Open** instead, jumping straight to the handoff panel.)
4. Enable the CDN toggle. Clicking by coordinate is flaky right after the navigation — drive it from JS, which also verifies:
   `const sw=document.querySelector('[role=switch]'); if(sw.getAttribute('aria-checked')!=='true') sw.click();`
   Do NOT "retry" a coordinate click — each click flips it, so a retry turns it back off.
5. Set **Asset link format** to *Optimized Lottie JSON*. The default is dotLottie and the CDN only serves the format you select; renaming `.lottie` → `.json` on the same URL is a 403, so there's no shortcut.

   **This dropdown is the one genuinely fragile step.** What works every time: click it as a **standalone `computer` call, never inside a `browser_batch`** (batched clicks get swallowed, and a second click just closes it), then verify it opened before selecting:
   `Array.from(document.querySelectorAll('*')).filter(e=>e.children.length===0&&/Optimized Lottie JSON/.test(e.textContent)).length`
   If it stays closed, click a neutral spot in the panel (~1400,630) first, or hit the chevron at the field's right edge (~1529,359) instead of its centre. Then pick the option in the NEXT call. Expect one or two retries.
6. Read the URL:
   `Array.from(document.querySelectorAll('input')).map(i=>i.value).filter(v=>v.includes('lottie.host')&&!v.includes('embed'))[0]`

Budget ~5–8 browser calls per animation. Domain permission is re-checked per `browser_batch`, so a batch cannot cross lottiefiles.com → app.lottiefiles.com; split it there.

Not every keyword has a `/free-animations/<kw>` landing page. Confirmed present: `crown`, `church`, `sword`, `princess`, `candle`, `knight`, `sewing`, `bricks`, `chef`, `sheep`, `hammer`, `farmer`, `clown`. Absent (land on /search, needing a click on **Search Animations**): `tiara`, `jester`.

**Falling back:** ~140 distinct Lottie URLs already ship across the game library, each aliased by what it depicts (`queen`, `police`, `trophy`, `sweets`, `townsperson`, …). Fine as placeholders, but they won't match a specific card.

## Asset planning at the start of a build

Plan and fetch assets **before** writing the game JSON, so URLs are ready to embed rather than retrofitted.

**Do without asking:** wallpaper (broad, calming theme) and banner (game-specific, cute/cartoony). Every game needs both — just fetch them and surface the picks for sign-off. See `Workflow.md (Cloudinary)`.

**Ask the user about, in one round-trip:** animations ("any animations come to mind — and when should they play?") and sound effects. Don't pepper them with separate questions.

If the user has no preference, **copy the pattern from the closest-genre game JSON** in `game_jsons/` rather than skipping — grab its `gameInitOptions.animations` and sound URLs verbatim, they're already hosted. Trick-taking games (Hearts, Euchre) reuse the standard "clap" for trick wins with a per-game winner animation; social deduction games use role-specific reveal stings; party/word games usually need one celebration animation plus a buzzer.

Order: name the genre → state the wallpaper/banner themes you'll search → ask about animations and sounds → run the workflows → embed URLs as you build.

**Dice showing a chosen result:** no free Lottie lands on a chosen face (25 checked, 2026-10-05). The fix is
`scripts/oxygen/gen_oxygen_dice.py`, which writes flat two-dice Lotties per face pair as plain JSON: shape layers,
pip layers parented to the die, and hold-keyframe opacity flicker. It uploads them as raw files. To preview them,
inject lottie-web and call `goToAndStop(frame, true)` per tile.

Related: `Workflow.md (Cloudinary)`, Braggart, `Workflow.md`, `Things to remember.md` §3.
