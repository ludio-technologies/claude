# Nexus puzzles (Connections-style)

**Nexus puzzles** = Ludio's Puzzgrid / NYT-Connections-style game (16 words → 4 hidden groups of 4). Admin UI: `try.ludio.gg/admin/puzzgrids` (prod — don't edit live). Related infra: `Workflow.md`, `admin credentials (ask Ankit)`.

**API (all OPEN, no auth, on both try.ludio.gg [prod] and ptr.ludio.gg [staging]):**
- `GET /api/puzzgrid` → full list (~414 prod). Row: `{id, createdAt, updatedAt, script, attempts, solved, difficulty}`; definition = the **`script`** field.
- **CREATE:** `POST /api/puzzgrid` body `{"script": {...}, "difficulty": <int>}` → 201 (returns the created row). (PUT is 404.)
- **DELETE:** `DELETE /api/puzzgrid/{id}` → 200. (PATCH `/api/puzzgrid/{id}` presumably updates.)
- Idempotency: POST always creates a new row (no upsert) — guard bulk pushes by skipping titles already present.

**Title numbering (discovered 2026-07):** existing numbered titles are difficulty-blocked — medium `#1`–`#100`, hard `#101`–`#200`, easy (difficulty 1) UNnumbered. For NEW puzzles the user chose blocks above 200: **Easy `#201`–`#300`, Medium `#301`–`#400`, Hard `#401`–`#500`**. Title format = `"#<n>. <Title>"` (number + flavor name; names are non-revealing, no hints). Existing #1–200 to be renumbered later. First batch pushed to PROD: 14 puzzles #201–204 (easy), #301–304 (medium), #401–406 (hard).

**`script` schema:**
```
{ "id": "",                       // leave EMPTY — don't generate
  "title": "<string>",
  "difficulty": "1" | "2" | "3",  // string; also a top-level int `difficulty` on the row
  "categories": [ <exactly 4> ] }
```
Each category: `{ "description": "<group name / clue>", "color": "<fixed>", "words": [<exactly 4 strings>] }`. Always 4 categories × 4 words = 16.

**Fixed color scheme (standard across ALL puzzles, by position — 413/413 consistent):**
- category[0] `#75DBCD` (teal) · category[1] `#AFE1AF` (light green) · category[2] `#F5CDA7` (peach) · category[3] `#FEDD00` (yellow)

**Authoring rule (CRITICAL — the fatal flaw to avoid):** every one of the 16 words must belong to EXACTLY ONE category — a word may only appear ONCE on the grid. Do NOT build a category around a "connector word" repeated across groups (e.g. "Court" in 4 senses) — that's invalid. Red herrings work the opposite way: put a DUAL-MEANING word in its true category while a DIFFERENT, already-FULL category merely tempts it (e.g. "Ford" → presidents, with the cars group full of other cars). For stem gimmicks ("___ BERRY", "COLD ___"), the stems live ONLY in the gimmick category; decoys are full of OTHER words the stems evoke (Mixed Bag: stems Straw/Blue/Black/Goose; Colours decoy = Teal/Crimson/Amber/Violet, NOT Blue/Black). Also avoid two genuinely-swappable dual words (Ford AND Lincoln both president+car → two valid solutions). Validate with: 4 cats × 4 words, no duplicate word within a puzzle, no repeated category or title. Reliable HARD gimmick types: stem±suffix/prefix, silent-letters, double-letters, hidden-word (word contains CAT/DOG/…), abstract-number (category "One/Two/…", clues are phrases meaning that number), leetspeak (8='ate', 2='to'). Homophone categories are HARD to fill 4 clean members — use sparingly.

**Difficulty:** "1" easy (~26), "2" medium (~158), "3" hard/trickiest (~230). 2026-07: generated 300 originals (100 per tier) → prod now 714. Easy = 4 distinct domains, minimal overlap; Medium = 1-2 dual-word herrings; Hard = gimmick category + heavy misdirection. Batch tooling in scratch `puzlib.py` (build/validate/push/verify via POST). Harder puzzles lean on wordplay + misdirection: fill-in-the-blank groups (`"_ stone"`, `"Mc_"`, `"_ cheese"`, `"_land"`), homophones, hidden words, and **red-herring overlap** (a word plausibly fits 2+ groups). Real examples: "Paparazzi" [Photography, "_ stone", Royals, Taylor Swift songs]; "Yummy!" [Mc_, "_ cheese", "_ fry", "_ bean"].
