# Nothing to Declare (Sheriff of Nottingham retheme) — build status (2026-10-13)

**ON PRODUCTION 2026-10-13 (Ankit's call), tagged new:** setup `b5a57d03-a785-4558-a820-d74c493ef3c5`
(try.ludio.gg), deck nothing_to_declare_cards `29f0f79e…` promoted first (same id on prod). Both verified
byte-identical to local. Future edits: PATCH the PROD setup id (and deck) too — never click the prod buttons again.

Airport customs. Each round one player is the Customs Officer; travelers swap, pack a suitcase face down,
declare it as one legal souvenir, then haggle bribes while the Officer opens suitcases or waves them through.
3–6 players, ~25 min, one game (everyone is the Officer once, twice at 3 players).

## Where it is

| thing | value |
|---|---|
| staging setup | `2e8bbb80-22fd-49e9-9726-09a9c8e19140` on ptr (copied from Old Money via admin Copy) — raw + describe pushed, re-GET matches byte-for-byte |
| deck | `nothing_to_declare_cards` `29f0f79e-159f-4309-b6ba-6d3f2b454887` (POSTed once; PATCH from now on) |
| game JSON | `game_jsons/nothing_to_declare.json` — validator 0 errors / 0 warnings |
| describe | `game_jsons/nothing_to_declare_describe.json` — 0 errors; tags card game, social deduction, set collection (all on prod) |
| generators | `scripts/nothing_to_declare/`: `gen_ntd_images.py` (Fluent 3D emoji cards + photos), `gen_ntd_media.py` (Noto Lotties + CC0 Freesound), `gen_ntd_cards.py`, `gen_ntd.py`, `push_staging.py` (`--verify`), `find_photos.py`, `find_sounds.py` |
| assets | Cloudinary `images/zee_games/nothing_to_declare/` (24 images, sha-verified), `animations/nothing_to_declare/` (8), `audio/nothing_to_declare/` (9) |
| board | review board `decisions/sheriff-of-nottingham` = keep, `build/sheriff-of-nottingham` = staging |

Play: https://ptr.ludio.gg/?setup=2e8bbb80-22fd-49e9-9726-09a9c8e19140 (not opened by me — no live test).

## Goods

Legal: Teddy Bears $2 (fine 2, bonus 20/10, 40 cards), Chocolate $3 (3, 15/10, 30), Coffee $3 (3, 15/10, 30),
Maple Syrup $4 (4, 10/5, 20). Contraband (fine $4): Surprise Eggs $6 (18), Cuban Cigars $7 (17), Exotic Lizards $8
(10), Fireworks $9 (5). 170 goods; discards are shuffled back into the draw pile when it runs low.
Changed from the approved list for art/IP: Snow Globes → Teddy Bears (no snow-globe emoji), Kinder Eggs →
Surprise Eggs (brand name), Haggis → Exotic Lizards (no haggis art). Rename in gen_ntd_cards / gen_ntd_images if wanted.

## Board (3 × 6)

Row 1: draw pile, discards, 4 DECLARE piles (show the bonus). Row 2: one suitcase per seat (face-down, counter;
label = declaration, then verdict; the Officer's slot holds the badge). Row 3: one stand per seat (face-up,
inspectable). Contraband waved through goes face down into the owner's video box. Main score = cash; second
score = goods smuggled (🤫). Hands: 6 goods + a price-list card.

## Deviations / decisions (beyond the approved cuts)

1. **No play-again vote** — one 25-min game ends after the last Officer (Old Money / Convoy convention).
   The proposal said "host vote at the end"; easy to add if wanted.
2. **Fixed roster** — no joining/leaving mid-game (seats, stands and Officer rotation are per player).
3. **Bots/time-outs declare** the legal souvenir they packed most of; a human's click otherwise wins.
4. **Bribe = one typed number** (public, shown over the traveler's face); the board hides during the input.
5. The Officer handles every suitcase (open or wave through); not choosing = waved through on time-out.

## Unverified engine assumptions (watch for these in the test)

- `moveCards` with `cardType` splits a suitcase (legal → stand, contraband → video box; declared type on a bust).
- `playCards facedown: true` into a public deck shows card backs; opening = move to a hidden deck and back
  with `facedown: false`, then `setInspectDeck` true so everyone can look inside.
- `createVideoboxDecks facedown: true` + `moveCards facedown: true` keep contraband hidden.
- Number `createInput` result `{playerId: value}`, floored and capped at the traveler's cash.
- Bots on 1–5-card `playCards` (swap, pack) with aiBotContext; mimo-v2.6-flash.
- A timed-out pack plays one random card; if that is the price list it is returned to the hand.

## 2026-10-13 — Ankit's first play-test fixes (pushed to staging)

- Second score reads "3 🤫" (space before the emoji).
- 3 players: a 2 × 6 board, the second row holding the 3 suitcases then the 3 stands. 4–6 players keep 3 rows.
- Suitcases are inspectable by their owner only (setDeckInspectors [owner], then setInspectDeck true; opened ->
  inspectors = everyone, back to the owner after the verdict). UNVERIFIED: whether the inspect view shows the
  owner's face-down cards face up.
- Swap plays reminder + Knockout's "discard phase" voice (audio/discard.mp3), waitForSoundEnd as in Knockout.
- During a suitcase's turn, the suitcase AND the declare pile it claims are highlighted gold.
- Contraband that gets through goes to hidden per-seat piles `smug_i`, revealed onto the stand at the end.
  The video box now shows the bribe: pre-built cards bribe_0 ("No bribe") to bribe_150 (set `bribes`), moved by
  name from `bribe_pool`; after the verdict the card goes to `bribe_spent` (recycled before the next bribe).
  Bribes are capped at $150. The input no longer shows the number over the face.
- Price list redrawn with a green LEGAL / red CONTRABAND bar down the left; the same art at 1160×1500 is the
  in-game cheat sheet (`gameInitOptions.cheatsheet`, label "Price list").

- Card labels are just the name ("Chocolate", "KEEP", "OPEN IT"); worth/fine/legality live on the art (Ankit).
- After an OPENED suitcase's animation, a notification: honest -> "Bo's suitcase is honest!" + what went to the
  stand + the fines the Officer paid (image: the souvenir); busted -> "Bo was smuggling!" + declared / through to
  the stand / confiscated ("1 Cuban Cigars, 2 Surprise Eggs") / fines paid, with the pictures of those goods.
  Waved-through suitcases get no notification (the stand shows it).

## Play-test checklist

1. Start with 3–4 players + bots; take the tutorial; check the 3×6 board, labels and hand strip.
2. Swap: play KEEP once, swap 2 goods once — hand back to 6 goods + price list.
3. Pack 3 cards incl. contraband; declare; label shows "Name: 3 Chocolate", cards stay face down.
4. As Officer: wave one through with a bribe (cash moves, contraband in video box, 🤫 +1), open an honest one
   (Officer pays fines), open a lying one (declared goods to stand, rest to discards, traveler pays).
5. Officer rotates each round (red border + badge); hands refill.
6. Game end: smuggled goods revealed onto stands, results pop-up (cash + goods + bonus), winner animation.
